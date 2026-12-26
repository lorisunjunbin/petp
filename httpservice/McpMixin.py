import json
import logging
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError, as_completed
from queue import SimpleQueue
from typing import Any, Callable, Generator, Optional

from cachetools import LRUCache

from httpservice.McpResources import McpResources
from httpservice.constants import HTTP_RESPONSE_KEY
from httpservice.handlers.HttpRequestHandler import HttpRequestHandler, RawJsonResponse, StreamingResponseData


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, '').strip()
    if not raw:
        return default
    try:
        v = int(raw)
        return v if v > 0 else default
    except ValueError:
        return default


class McpMixin:
    """Shared MCP protocol helpers for HttpServer and BackgroundHttpServer."""

    _normalized_tools_cache_key: tuple | None = None
    _normalized_tools_cache_val: list[dict] = []
    _output_schema_cache: LRUCache = LRUCache(maxsize=256)
    _executor: Optional[ThreadPoolExecutor] = None
    _EXECUTOR_MAX_WORKERS: int = _int_env(
        'PETP_MCP_MAX_WORKERS', min(32, (os.cpu_count() or 4) * 4)
    )

    # ------------------------------------------------------------------
    # SSE helpers
    # ------------------------------------------------------------------

    def _mcp_response(self, payload: dict, handler: HttpRequestHandler,
                       session_id: Optional[str] = None):
        accept = handler.headers.get("Accept", "") if handler else ""
        if "text/event-stream" in accept:
            return self._single_sse_response(payload, session_id)
        headers = {}
        if session_id:
            headers["mcp-session-id"] = session_id
        json_body = json.dumps(payload)
        return RawJsonResponse(json_body, headers, status_code=200)

    def _single_sse_response(self, payload: dict, session_id: Optional[str] = None) -> StreamingResponseData:
        return StreamingResponseData(
            self._single_sse_chunk(payload),
            self._build_sse_headers(session_id),
            content_type="text/event-stream",
            status_code=200,
        )

    def _single_sse_chunk(self, payload: dict) -> Generator[str, None, None]:
        yield self._sse_event(payload)

    @staticmethod
    def _sse_event(payload: dict) -> str:
        return f"event: message\ndata: {json.dumps(payload)}\n\n"

    @staticmethod
    def _build_sse_headers(session_id: Optional[str] = None) -> dict[str, str]:
        headers = {
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
        if session_id:
            headers["mcp-session-id"] = session_id
        return headers

    @staticmethod
    def _extract_session_id(handler: HttpRequestHandler) -> Optional[str]:
        return (
            handler.headers.get("mcp-session-id")
            or handler.headers.get("MCP-Session-Id")
            or handler.headers.get("Mcp-Session-Id")
        )

    # ------------------------------------------------------------------
    # Tool normalization (PETP internal -> MCP tools/list schema)
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_tool_value(value: Any) -> dict:
        if isinstance(value, dict):
            return value
        if not isinstance(value, str) or not value.strip():
            return {}
        normalized = (
            value.replace("“", '"')
            .replace("”", '"')
            .replace("\n", "")
            .replace("：", ":")
        )
        try:
            return json.loads(normalized)
        except json.JSONDecodeError:
            logging.exception("Failed to parse tool value: %s", value)
            return {}

    @staticmethod
    def _compact_schema(schema: dict) -> dict:
        """Remove internal/redundant fields from a schema before sending to MCP client."""
        if not schema or "properties" not in schema:
            return schema
        cleaned = {k: v for k, v in schema.items() if k != "title"}
        cleaned["properties"] = {}
        for name, prop in schema.get("properties", {}).items():
            compact_prop = {}
            for k, v in prop.items():
                if k == "mapKey":
                    continue
                if k == "title" and v == name:
                    continue
                if k == "description" and (not v or not str(v).strip()):
                    continue
                compact_prop[k] = v
            cleaned["properties"][name] = compact_prop
        return cleaned

    @staticmethod
    def _build_input_schema(key: str, parsed: dict) -> Optional[dict]:
        if parsed.get("inputSchema"):
            return parsed["inputSchema"]
        params = parsed.get("params")
        if isinstance(params, list):
            clean_params = [p for p in params if isinstance(p, str) and p.strip()]
            return {
                "title": f"{key}Arguments",
                "type": "object",
                "properties": {p: {"title": p, "type": "string"} for p in clean_params},
                "required": clean_params,
            }
        return None

    @staticmethod
    def _build_output_schema(key: str, parsed: dict) -> Optional[dict]:
        if parsed.get("outputSchema"):
            return parsed["outputSchema"]
        out_params = parsed.get("outParams")
        if isinstance(out_params, list):
            clean_params = [p for p in out_params if isinstance(p, str) and p.strip()]
            if clean_params:
                return {
                    "title": f"{key}Output",
                    "type": "object",
                    "properties": {p: {"title": p, "type": "string"} for p in clean_params},
                    "required": clean_params,
                }
        return None

    _ANNOTATION_HINTS = ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")

    @classmethod
    def _build_annotations(cls, parsed: dict) -> dict:
        """Pass through MCP tool annotations declared in mcp_desc.

        Only the spec-defined keys are forwarded: the four *Hint booleans plus
        an optional human-readable title. Absent/ill-typed values are dropped.
        """
        src = parsed.get("annotations")
        if not isinstance(src, dict):
            return {}
        out: dict = {}
        title = src.get("title")
        if isinstance(title, str) and title.strip():
            out["title"] = title
        for hint in cls._ANNOTATION_HINTS:
            if isinstance(src.get(hint), bool):
                out[hint] = src[hint]
        return out

    def _normalize_tools(self, tools_petp: Any) -> list[dict]:
        if not isinstance(tools_petp, dict):
            return []
        cache_key = tuple(sorted(tools_petp.items()))
        if cache_key == self._normalized_tools_cache_key:
            return self._normalized_tools_cache_val
        result = []
        for key, value in tools_petp.items():
            parsed = self._parse_tool_value(value)
            tool: dict = {
                "name": key,
                "description": parsed.get("desc") or key,
            }
            title = parsed.get("title")
            if isinstance(title, str) and title.strip():
                tool["title"] = title
            annotations = self._build_annotations(parsed)
            if annotations:
                tool["annotations"] = annotations
            input_schema = self._build_input_schema(key, parsed) or {
                "type": "object",
                "properties": {},
            }
            tool["inputSchema"] = self._compact_schema(input_schema)
            output_schema = self._build_output_schema(key, parsed)
            if output_schema:
                tool["outputSchema"] = self._compact_schema(output_schema)
            result.append(tool)
        self._normalized_tools_cache_key = cache_key
        self._normalized_tools_cache_val = result
        self._output_schema_cache.clear()
        return result

    # ------------------------------------------------------------------
    # tools/call result helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_mcp_text(payload: Any) -> str:
        if isinstance(payload, str):
            return payload
        return json.dumps(payload, ensure_ascii=False, default=str)

    @staticmethod
    def _build_output_from_schema(data: dict, output_schema: dict) -> dict:
        properties = output_schema.get("properties", {})
        result = {}
        for prop_name, prop_spec in properties.items():
            dc_key = prop_spec.get("mapKey") or prop_name
            if '{' in dc_key and '}' in dc_key:
                try:
                    value = eval(f"f'{dc_key}'", {"__builtins__": {}}, data)
                except Exception:
                    continue
            elif dc_key in data:
                value = data[dc_key]
            else:
                continue
            declared_type = prop_spec.get("type")
            if declared_type == "string" and not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False, default=str)
            result[prop_name] = value
        return result

    @staticmethod
    def _strip_meta_for_client(result: Any) -> Any:
        if not isinstance(result, dict):
            return result
        return {k: v for k, v in result.items() if k != "meta"}

    @staticmethod
    def _is_mcp_error_result(result: Any) -> bool:
        if isinstance(result, dict):
            if "ok" in result:
                return not bool(result.get("ok"))
            if result.get("error"):
                return True
        return False

    @staticmethod
    def _extract_business_response(runtime_result: Any) -> Any:
        if not isinstance(runtime_result, dict):
            return runtime_result
        if not bool(runtime_result.get("ok")):
            return runtime_result
        data = runtime_result.get("data")
        if not isinstance(data, dict):
            return data
        response_key = data.get(HTTP_RESPONSE_KEY)
        if not isinstance(response_key, str) or not response_key:
            legacy_key = data.get("http_response_key")
            if isinstance(legacy_key, str) and legacy_key:
                response_key = legacy_key
        if isinstance(response_key, str) and response_key in data:
            return data.get(response_key)
        if "http_response" in data:
            return data.get("http_response")
        return data

    def _get_output_schema(self, tool_name: str, tools_getter: Callable) -> Optional[dict]:
        if tool_name in self._output_schema_cache:
            return self._output_schema_cache[tool_name]
        raw = tools_getter().get(tool_name)
        schema = None
        if raw:
            parsed = self._parse_tool_value(raw)
            s = parsed.get("outputSchema")
            if isinstance(s, dict) and s.get("properties"):
                schema = s
        self._output_schema_cache[tool_name] = schema
        return schema

    def _build_tools_call_result(self, tool_name: str, raw_result: Any, tools_getter) -> tuple[Any, Any]:
        """Return (client_result, structured_content) for a tools/call response.

        *tools_getter* is a zero-arg callable that returns the tools dict.
        """
        if self._is_mcp_error_result(raw_result):
            error_msg = ""
            if isinstance(raw_result, dict):
                error_msg = raw_result.get("error") or ""
            structured_content = {"error": error_msg} if error_msg else {"error": "execution failed"}
            self._log_tool_output(tool_name, structured_content)
            return structured_content, structured_content

        output_schema = self._get_output_schema(tool_name, tools_getter)

        if output_schema and isinstance(raw_result, dict) and raw_result.get("ok"):
            data = raw_result.get("data", {}) if isinstance(raw_result.get("data"), dict) else {}
            client_result = self._build_output_from_schema(data, output_schema)
        else:
            extracted = self._extract_business_response(raw_result)
            client_result = self._strip_meta_for_client(extracted)

        structured_content = client_result if isinstance(client_result, dict) else {"result": client_result}
        self._log_tool_output(tool_name, structured_content)
        return client_result, structured_content

    _TOOL_OUTPUT_LOG_LIMIT: int = 2000

    @classmethod
    def _log_tool_output(cls, tool_name: str, structured_content: Any) -> None:
        """Log a tools/call result: a bounded head at INFO, the whole payload at DEBUG."""
        text = cls._to_mcp_text(structured_content)
        head = text if len(text) <= cls._TOOL_OUTPUT_LOG_LIMIT else \
            text[:cls._TOOL_OUTPUT_LOG_LIMIT] + f"... [+{len(text) - cls._TOOL_OUTPUT_LOG_LIMIT} chars]"
        logging.info("MCP tools/call output for %s: %s", tool_name, head)
        logging.debug("MCP tools/call output for %s: %s", tool_name, text)

    _MCP_CONTENT_KEY = "_mcp_content"
    _VALID_CONTENT_TYPES = ("text", "image", "audio", "resource", "resource_link")

    def _build_content_blocks(self, tool_name: str, raw_result: Any,
                               structured_content: Any, is_error: bool) -> list[dict]:
        """Build the MCP ``content`` array for a tools/call result.

        Default: one text block (the serialized structured content / error).
        Multi-modal opt-in: a tool may populate ``data._mcp_content`` with a
        spec-shaped content list (image/audio/resource/resource_link blocks);
        when present and well-formed it is returned verbatim.
        """
        if not is_error:
            blocks = self._extract_mcp_content(raw_result)
            if blocks is not None:
                return blocks
        if is_error:
            error_msg = structured_content.get("error", "unknown error") if isinstance(structured_content, dict) else "unknown error"
            text = f"{tool_name}: error: {error_msg}"
        else:
            text = f"{tool_name}: {self._to_mcp_text(structured_content)}"
        return [{"type": "text", "text": text}]

    @classmethod
    def _extract_mcp_content(cls, raw_result: Any) -> Optional[list[dict]]:
        """Return a caller-supplied content list from data._mcp_content, if valid."""
        if not isinstance(raw_result, dict):
            return None
        data = raw_result.get("data")
        if not isinstance(data, dict):
            return None
        blocks = data.get(cls._MCP_CONTENT_KEY)
        if not isinstance(blocks, list) or not blocks:
            return None
        for b in blocks:
            if not isinstance(b, dict) or b.get("type") not in cls._VALID_CONTENT_TYPES:
                return None
        return blocks

    @classmethod
    def _strip_mcp_content(cls, structured: Any) -> Any:
        """Drop the internal _mcp_content key from structuredContent if present."""
        if isinstance(structured, dict) and cls._MCP_CONTENT_KEY in structured:
            return {k: v for k, v in structured.items() if k != cls._MCP_CONTENT_KEY}
        return structured

    def _mcp_tools_call_json_response(self, request_id: Any, session_id: Optional[str],
                                       raw_result: Any, tool_name: str,
                                       tools_getter: Callable, handler: 'HttpRequestHandler') -> StreamingResponseData:
        client_result, structured_content = self._build_tools_call_result(
            tool_name, raw_result, tools_getter
        )
        is_error = self._is_mcp_error_result(raw_result)
        content_blocks = self._build_content_blocks(tool_name, raw_result, structured_content, is_error)
        structured_content = self._strip_mcp_content(structured_content)
        if isinstance(raw_result, dict) and raw_result.get("meta") is not None:
            logging.info("MCP tools/call meta for %s: %s", tool_name,
                         json.dumps(raw_result.get("meta"), ensure_ascii=False, default=str))
        resp = {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": content_blocks,
                "structuredContent": structured_content,
                "isError": is_error,
            },
        }
        return self._mcp_response(resp, handler, session_id)

    @staticmethod
    def _wants_sse(handler: 'HttpRequestHandler') -> bool:
        accept = handler.headers.get("Accept", "") if handler else ""
        return "text/event-stream" in accept

    def _get_executor(self) -> ThreadPoolExecutor:
        if self._executor is None or self._executor._shutdown:
            self._executor = ThreadPoolExecutor(max_workers=self._EXECUTOR_MAX_WORKERS)
        return self._executor

    def _shutdown_executor(self) -> None:
        if self._executor is not None:
            self._executor.shutdown(wait=False)
            self._executor = None

    def _run_with_timeout(self, fn: Callable[[], Any], timeout: int,
                          cancel_event: Optional[threading.Event] = None) -> Any:
        future = self._get_executor().submit(fn)
        try:
            return future.result(timeout=timeout)
        except FuturesTimeoutError:
            # nobody waits for this run any more: tell it to stop before its next task
            if cancel_event is not None:
                cancel_event.set()
            return {"ok": False, "error": f"Tool execution timed out after {timeout}s"}

    _PROGRESS_INTERVAL: int = 1
    _FAST_CHECK_TIMEOUT: float = 0.05

    def _run_with_progress(self, fn: Callable[[], Any], timeout: int,
                            tool_name: str, progress_queue: Optional[SimpleQueue] = None,
                            cancel_event: Optional[threading.Event] = None) -> Generator[Any, None, None]:
        future = self._get_executor().submit(fn)
        try:
            result = future.result(timeout=self._FAST_CHECK_TIMEOUT)
            self._drain_progress(progress_queue, tool_name)
            yield result
            return
        except FuturesTimeoutError:
            pass
        elapsed = 0
        while not future.done():
            if cancel_event is not None and cancel_event.is_set():
                return
            try:
                result = future.result(timeout=self._PROGRESS_INTERVAL)
                self._drain_progress(progress_queue, tool_name)
                yield result
                return
            except FuturesTimeoutError:
                elapsed += self._PROGRESS_INTERVAL
                if elapsed >= timeout:
                    if cancel_event is not None:
                        cancel_event.set()
                    yield {"ok": False, "error": f"Tool execution timed out after {timeout}s"}
                    return
                drained = self._drain_progress(progress_queue, tool_name)
                if drained:
                    for evt in drained:
                        if cancel_event is not None and cancel_event.is_set():
                            return
                        yield evt
                else:
                    yield self._sse_event({
                        "jsonrpc": "2.0",
                        "method": "notifications/message",
                        "params": {"level": "info", "data": f"[{tool_name}] still running... ({elapsed}s)"},
                    })
        if cancel_event is not None and cancel_event.is_set():
            return
        self._drain_progress(progress_queue, tool_name)
        yield future.result()

    def _drain_progress(self, queue: Optional[SimpleQueue], tool_name: str) -> list[str]:
        if queue is None:
            return []
        events = []
        while not queue.empty():
            msg = queue.get_nowait()
            text = self._format_progress_for_mcp(msg)
            events.append(self._sse_event({
                "jsonrpc": "2.0",
                "method": "notifications/message",
                "params": {"level": "info", "data": f"[{tool_name}] {text}"},
            }))
        return events

    @staticmethod
    def _format_progress_for_mcp(msg: Any) -> str:
        if isinstance(msg, dict) and msg.get("type") == "task":
            phase = msg.get("phase", "")
            idx = msg["index"]
            total = msg["total"]
            task_type = msg.get("task_type", "")
            duration = msg.get("duration_ms")
            if phase == "done" and duration is not None:
                return f"[{idx}/{total}] {task_type} done ({duration}ms)"
            return f"[{idx}/{total}] {task_type} {phase}"
        if isinstance(msg, dict) and msg.get("type") == "execution":
            return f"execution {msg.get('exec', '')} {msg.get('phase', '')}"
        return str(msg)

    # ------------------------------------------------------------------
    # Batch request support
    # ------------------------------------------------------------------

    def _handle_mcp_batch(self, handler: 'HttpRequestHandler', batch: list,
                           single_handler: Callable) -> StreamingResponseData:
        session_id = self._extract_session_id(handler)
        responses: list[dict] = [None] * len(batch)
        tool_call_indices: list[int] = []

        for i, item in enumerate(batch):
            if not isinstance(item, dict):
                responses[i] = {
                    "jsonrpc": "2.0", "id": None,
                    "error": {"code": -32600, "message": "Invalid Request"},
                }
                continue
            if item.get("method") == "tools/call":
                tool_call_indices.append(i)
            else:
                result = single_handler(handler, item)
                responses[i] = self._extract_response_from_result(result)

        if tool_call_indices:
            futures = {}
            for i in tool_call_indices:
                future = self._get_executor().submit(self._execute_batch_tool_call, handler, batch[i], single_handler)
                futures[future] = i
            for future in as_completed(futures):
                i = futures[future]
                try:
                    responses[i] = future.result()
                except Exception as e:
                    responses[i] = {
                        "jsonrpc": "2.0", "id": batch[i].get("id"),
                        "error": {"code": -32603, "message": str(e)},
                    }

        final = [r for r in responses if r is not None]
        resp_payload = final if len(final) > 1 else (final[0] if final else {})
        return self._single_sse_response(resp_payload, session_id)

    def _execute_batch_tool_call(self, handler: 'HttpRequestHandler', item: dict,
                                  single_handler: Callable) -> dict:
        result = single_handler(handler, item)
        return self._extract_response_from_result(result)

    @staticmethod
    def _extract_response_from_result(result) -> dict:
        if isinstance(result, RawJsonResponse):
            return json.loads(result.body)
        if isinstance(result, StreamingResponseData):
            for chunk in result.iterator:
                if chunk.startswith("event: message\ndata: "):
                    data_str = chunk.split("data: ", 1)[1].rstrip("\n")
                    try:
                        parsed = json.loads(data_str)
                        if "id" in parsed:
                            return parsed
                    except json.JSONDecodeError:
                        pass
            return {}
        elif isinstance(result, dict):
            return result
        return {}

    # ------------------------------------------------------------------
    # MCP protocol frames
    # ------------------------------------------------------------------

    def _mcp_initialize_response(self, request_id: Any, protocol_version: str, session_id: str,
                                  server_name: str, handler: Optional[HttpRequestHandler] = None) -> StreamingResponseData:
        resp = {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {},
                },
                "serverInfo": {"name": server_name, "version": "1.0.0"},
            },
        }
        return self._mcp_response(resp, handler, session_id)

    def _mcp_initialized_response(self, session_id: Optional[str]) -> StreamingResponseData:
        headers = {}
        if session_id:
            headers["mcp-session-id"] = session_id
        return StreamingResponseData(
            iter([]),
            headers,
            content_type="text/plain",
            status_code=202,
        )

    def _mcp_tools_list_response(self, request_id: Any, session_id: Optional[str],
                                  tools_petp: Any, handler: Optional[HttpRequestHandler] = None) -> StreamingResponseData:
        tools_payload = self._normalize_tools(tools_petp)
        resp = {"jsonrpc": "2.0", "id": request_id, "result": {"tools": tools_payload}}
        logging.debug("PETP MCP Tools: %s", json.dumps(resp))
        return self._mcp_response(resp, handler, session_id)

    def _mcp_resources(self, handler: HttpRequestHandler, payload: dict):
        session_id = self._extract_session_id(handler)
        resp = {"jsonrpc": "2.0", "id": payload.get("id")}
        params = payload.get("params", {})
        try:
            if not isinstance(params, dict):
                raise ValueError("Invalid params: expected an object")
            method = payload["method"]
            if method in ("resources/list", "resources/templates/list"):
                # The complete static catalogue fits in one page; no cursors are issued.
                if "cursor" in params:
                    raise ValueError("Invalid cursor")
                if method == "resources/list":
                    resp["result"] = {"resources": McpResources().list_resources()}
                else:
                    resp["result"] = {"resourceTemplates": []}
            else:
                resp["result"] = {"contents": [McpResources().read_resource(params.get("uri"))]}
        except FileNotFoundError:
            resp["error"] = {"code": -32002, "message": "Resource not found",
                             "data": {"uri": params.get("uri")}}
        except ValueError:
            resp["error"] = {"code": -32602, "message": "Invalid resource parameters"}
        except OSError:
            logging.exception("MCP resource access failed")
            resp["error"] = {"code": -32603, "message": "Failed to access resource"}
        return self._mcp_response(resp, handler, session_id)

    def _mcp_method_not_found(self, request_id: Any, method: str,
                               session_id: Optional[str], handler: Optional[HttpRequestHandler] = None) -> StreamingResponseData:
        resp = {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
        return self._mcp_response(resp, handler, session_id)

    def _mcp_ping_response(self, request_id: Any, session_id: Optional[str],
                            handler: Optional[HttpRequestHandler] = None) -> StreamingResponseData:
        """MCP ping: an empty result acknowledges liveness (spec §ping)."""
        resp = {"jsonrpc": "2.0", "id": request_id, "result": {}}
        return self._mcp_response(resp, handler, session_id)

    @staticmethod
    def _generate_request_id() -> str:
        return str(uuid.uuid4())
