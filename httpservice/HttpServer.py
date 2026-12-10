import json
import logging
import threading
import time
import uuid
import weakref
from collections import OrderedDict
from http.server import ThreadingHTTPServer
from typing import Any, Callable, Generator, Optional, Union

import wx

from httpservice.auth.OAuth2JwtProvider import build_auth_provider
from httpservice.HttpServerBaseMixin import HttpServerBaseMixin
from httpservice.HttpMetrics import HttpMetrics
from httpservice.McpMixin import McpMixin
from httpservice.handlers.HttpRequestHandler import HttpRequestHandler, StreamingResponseData
from mvp.presenter import PETPPresenter
from mvp.presenter.event.PETPEvent import PETPEvent
from utils.SecretUtil import resolve_secret


class HttpServer(HttpServerBaseMixin, McpMixin):
    """Embedded HTTP server that exposes PETP executions as REST and MCP endpoints.

    Supports two API styles:
      - PETP REST API  (/petp/exec, /petp/tools, /petp/result)
      - MCP Streamable HTTP (/mcp) following the JSON-RPC 2.0 based MCP protocol.

    Results from asynchronous executions are stored in an in-memory LRU cache
    with background cleanup of expired entries.
    """

    # Maximum number of results to keep in the in-memory cache
    MAX_RESULTS_CACHE: int = 1000
    # Interval (seconds) between expired-result cleanup sweeps
    CLEANUP_INTERVAL: int = 60
    # Minimum timeout for sync waits (10 minutes)
    MIN_HTTP_TIMEOUT_SECONDS: int = 600

    # ------------------------------------------------------------------
    # Construction & route registration
    # ------------------------------------------------------------------

    def __init__(self, presenter: PETPPresenter) -> None:
        """Initialize the HTTP server.

        Args:
            presenter: The PETP MVP presenter that drives business logic.
        """
        self.p: PETPPresenter = presenter
        self._port: int = int(presenter.m.http_port)
        self._timeout: int = max(int(presenter.m.http_request_timeout), self.MIN_HTTP_TIMEOUT_SECONDS)
        self._token: Optional[str] = resolve_secret(presenter.m.http_request_token)
        self._auth_provider = build_auth_provider(presenter.m)
        self._host: str = ""  # Empty string = listen on all interfaces
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._running: bool = False

        # Ordered dict gives FIFO eviction when the cache is full
        self._result_store: OrderedDict[str, Any] = OrderedDict()
        # Weak refs avoid memory leaks: once no thread waits on an event it is GC'd
        self._result_events: weakref.WeakValueDictionary[str, threading.Event] = (
            weakref.WeakValueDictionary()
        )
        self._result_lock: threading.RLock = threading.RLock()
        self._result_timestamps: dict[str, float] = {}

        # Background sweeper for stale results
        self._stop_cleanup: threading.Event = threading.Event()
        self._cleanup_thread: threading.Thread = threading.Thread(
            target=self._cleanup_expired_results, daemon=True
        )
        self._cleanup_thread.start()

        # Metrics: same surface as BG. Read 4 keys from PETPModel (auto-bound from yaml).
        m = presenter.m
        metrics_enabled = bool(getattr(m, "metrics_enabled", True))
        self._metrics: Optional[HttpMetrics] = (
            HttpMetrics(
                slow_threshold_ms=int(getattr(m, "metrics_slow_threshold_ms", 5000)),
                quantile_window=int(getattr(m, "metrics_quantile_window", 256)),
                executor_provider=lambda: getattr(self, "_executor", None),
            ) if metrics_enabled else None
        )
        self._metrics_log_interval: int = int(getattr(m, "metrics_log_interval_seconds", 60))

        # Wire handler to the presenter's view and to this server instance
        HttpRequestHandler.register_view(presenter.v)
        HttpRequestHandler.register_server(self)

        # Register REST + MCP routes
        HttpRequestHandler.register_routes(self._build_route_map())

    def _build_route_map(self) -> dict[str, Callable]:
        """Return the mapping from ``METHOD:path`` strings to handler callables."""
        return {
            "GET:/": self._handle_index,
            "GET:/health": self._handle_health,
            "GET:/petp/tools": self._handle_petp_tools,
            "POST:/petp/exec": self._handle_petp_event,
            "GET:/petp/result": self._handle_result_check,
            "GET:/petp/metrics": self._handle_metrics,
            "GET:/mcp": self._handle_mcp_get,
            "POST:/mcp": self._handle_mcp,
            "DELETE:/mcp": self._handle_mcp,
            "GET:/.well-known/oauth-protected-resource": self._handle_oauth_protected_resource,
        }

    # ------------------------------------------------------------------
    # Index & health endpoints
    # ------------------------------------------------------------------

    def _handle_index(self, handler: HttpRequestHandler, params: Optional[dict] = None) -> dict:
        """Return a human-readable summary of available endpoints."""
        logging.debug("_handle_index params: %s", params)
        return {
            "server": "PETP HTTP Server",
            "available_endpoints": [
                {
                    "description": "Check server status",
                    "uri": "/health",
                    "method": "GET",
                },
                {
                    "description": "Trigger a PETP event - run get recent data from news.ceic.ac.cn",
                    "uri": "/petp/exec",
                    "method": "POST",
                    "payload": {
                        "wait_for_result": "true | false",
                        "action": "execution",
                        "params": {
                            "execution": "OOTB_BS4_GET_DATA_FROM_news.ceic.ac.cn",
                            "fromHTTPService": "true",
                        },
                    },
                },
                {
                    "description": "List available tools",
                    "uri": "/petp/tools",
                    "method": "GET",
                },
                {
                    "description": (
                        "Poll a previously submitted request. "
                        "Use the request_id returned by /exec when wait_for_result=false."
                    ),
                    "uri": "/petp/result?request_id={request_id}",
                    "method": "GET",
                },
                {
                    "description": "Standard MCP Streamable HTTP endpoint",
                    "uri": "/mcp",
                    "method": "GET | POST | DELETE",
                },
                {
                    "description": "HTTP metrics snapshot (per-endpoint counters, latency p50/p95/p99, executor state, slow log)",
                    "uri": "/petp/metrics",
                    "method": "GET",
                },
            ],
        }

    # ------------------------------------------------------------------
    # PETP REST API
    # ------------------------------------------------------------------

    def _handle_petp_tools(self, handler: HttpRequestHandler, payload: dict) -> dict:
        """Return the full list of PETP execution tools."""
        err = self._require_token(handler)
        if err is not None:
            return err
        logging.debug("_handle_petp_tools payload: %s", payload)
        return self.p.get_tools()

    def _handle_petp_event(
        self, handler: HttpRequestHandler, payload: Optional[dict]
    ) -> Union[dict, tuple]:
        """Execute a PETP event synchronously or asynchronously.

        If ``wait_for_result`` is *True* (default), the call blocks until the
        execution finishes or the timeout expires.  Otherwise a ``request_id``
        is returned immediately and the client can poll ``/petp/result``.
        """
        err = self._require_token(handler)
        if err is not None:
            return err
        logging.debug("_handle_petp_event payload: %s", payload)

        if not payload or "action" not in payload or "params" not in payload:
            return {"error": "Missing required 'action' or 'params' parameter"}, 400

        # Normalize the wait_for_result flag
        wait_for_result = payload.get("wait_for_result", True)
        if not isinstance(wait_for_result, bool):
            wait_for_result = str(wait_for_result).lower() == "true"

        request_id: str = self._generate_request_id()
        payload["params"][HttpRequestHandler.get_request_id_key()] = request_id

        # Dispatch the event to the wxPython view (asynchronous execution)
        wx.PostEvent(
            HttpRequestHandler.get_view(),
            PETPEvent(PETPEvent.HTTP_REQUEST, payload),
        )

        # Fire-and-forget mode: return the request_id immediately
        if not wait_for_result:
            return {
                "status": "pending",
                "request_id": request_id,
                "message": "Request is being processed. Use GET /petp/result?request_id=<id> to check status.",
            }

        # Synchronous mode: block until the result arrives or times out
        result = self._get_and_remove_result(request_id, timeout=self._timeout)
        if result is None:
            return {"error": "Request timed out"}, 408

        return result

    def _handle_result_check(
        self, handler: HttpRequestHandler, params: Optional[dict] = None
    ) -> Union[dict, tuple]:
        """Poll the result of a previously submitted asynchronous request."""
        err = self._require_token(handler)
        if err is not None:
            return err
        logging.debug("_handle_result_check params: %s", params)

        if not params or "request_id" not in params:
            return {"error": "Missing request_id parameter"}, 400

        request_id: str = params["request_id"]
        result = self.get_result(request_id)

        if result is None:
            # Distinguish "still processing" from "unknown / expired"
            with self._result_lock:
                if request_id in self._result_events:
                    return {
                        "status": "pending",
                        "request_id": request_id,
                        "message": "Request is still being processed",
                    }
            return {"error": "Request not found or expired"}, 404

        return result

    def _handle_metrics(
        self, handler: HttpRequestHandler, params: Optional[dict] = None
    ) -> Union[dict, tuple]:
        """Return a JSON snapshot of per-endpoint metrics. Same shape as BG."""
        err = self._require_token(handler)
        if err is not None:
            return err
        if self._metrics is None:
            return {"error": "metrics disabled"}, 503
        return self._metrics.snapshot()

    # ------------------------------------------------------------------
    # MCP (Model Context Protocol) endpoints
    # ------------------------------------------------------------------

    def _handle_mcp(
        self, handler: HttpRequestHandler, params: Optional[dict] = None
    ) -> Union[dict, tuple, StreamingResponseData]:
        """Entry point for the MCP Streamable HTTP transport.

        Routes the request to a dedicated handler based on the ``method`` field
        in the JSON-RPC body.
        """
        params = params or {}

        err = self._require_token(handler)
        if err is not None:
            return err

        # Batch request support
        if '_batch' in params:
            return self._handle_mcp_batch(handler, params['_batch'], self._handle_mcp)

        method: Optional[str] = params.get("method")

        if not method:
            session_id = self._extract_session_id(handler)
            return self._mcp_method_not_found(params.get("id"), "(empty)", session_id, handler)

        dispatch: dict[str, Callable] = {
            "initialize": self._mcp_initialize,
            "notifications/initialized": self._mcp_initialized,
            "tools/list": self._mcp_tools_list,
            "tools/call": self._mcp_tools_call,
            "resources/list": self._mcp_resources,
            "resources/read": self._mcp_resources,
            "resources/templates/list": self._mcp_resources,
            "ping": self._mcp_ping,
        }

        handler_fn: Optional[Callable] = dispatch.get(method)
        if handler_fn:
            return handler_fn(handler, params)

        logging.warning("_handle_mcp unsupported method: %s", method)
        session_id: Optional[str] = self._extract_session_id(handler)
        return self._mcp_method_not_found(params.get("id"), method, session_id, handler)

    # ---- MCP protocol handlers ----

    def _mcp_initialize(
        self, handler: HttpRequestHandler, params: dict
    ) -> StreamingResponseData:
        session_id: str = uuid.uuid4().hex + uuid.uuid4().hex
        protocol_version: str = params.get("params", {}).get("protocolVersion") or "2025-11-25"
        return self._mcp_initialize_response(params.get("id"), protocol_version, session_id, "PETP MCP server", handler)

    def _mcp_initialized(
        self, handler: HttpRequestHandler, params: dict
    ) -> StreamingResponseData:
        session_id: Optional[str] = self._extract_session_id(handler)
        return self._mcp_initialized_response(session_id)

    def _mcp_ping(
        self, handler: HttpRequestHandler, params: dict
    ) -> StreamingResponseData:
        session_id: Optional[str] = self._extract_session_id(handler)
        return self._mcp_ping_response(params.get("id"), session_id, handler)

    def _mcp_tools_list(
        self, handler: HttpRequestHandler, params: dict
    ) -> StreamingResponseData:
        session_id: Optional[str] = self._extract_session_id(handler)
        return self._mcp_tools_list_response(params.get("id"), session_id, self.p.get_tools(), handler)

    def _mcp_tools_call(
        self, handler: HttpRequestHandler, payload: dict
    ) -> StreamingResponseData:
        """Handle ``tools/call``: stream a progress notification then the final result."""
        request_id = payload.get("id")
        session_id: Optional[str] = self._extract_session_id(handler)
        action: str = payload.get("params", {}).get("name", "")
        arguments: dict = payload.get("params", {}).get("arguments", {})
        if not action:
            return self._single_sse_response(
                {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {"code": -32602, "message": "Invalid params: params.name is required"},
                },
                session_id,
            )
        message: str = arguments.get("message") or ""
        arguments_json: str = json.dumps(arguments, ensure_ascii=False)
        question_info = f"call tool: {action} with params: {arguments_json}"
        if message:
            question_info += f", message: {message}"
        logging.info("MCP tools/call: %s", question_info)

        if not self._wants_sse(handler):
            petp_param: dict = {"execution": action}
            petp_param.update(arguments)
            raw_result = self._run_with_timeout(
                lambda: self._handle_petp_event(handler, {"action": "execution", "params": petp_param}),
                self._timeout,
            )
            return self._mcp_tools_call_json_response(
                request_id, session_id, raw_result, action,
                self.p.get_tools, handler,
            )

        def _stream_call_result() -> Generator[str, None, None]:
            """Yield SSE frames: first a progress notification, then the tool result."""
            yield self._sse_event({
                "jsonrpc": "2.0",
                "method": "notifications/message",
                "params": {"level": "info", "data": question_info},
            })

            petp_param: dict = {"execution": action}
            petp_param.update(arguments)
            result = None
            for item in self._run_with_progress(
                lambda: self._handle_petp_event(handler, {"action": "execution", "params": petp_param}),
                self._timeout, action,
                cancel_event=cancel_event,
            ):
                if isinstance(item, str):
                    yield item
                else:
                    result = item

            if cancel_event.is_set():
                return

            client_result, structured_content = self._build_tools_call_result(
                action, result, self.p.get_tools
            )
            is_error = self._is_mcp_error_result(result)
            content_blocks = self._build_content_blocks(action, result, structured_content, is_error)
            structured_content = self._strip_mcp_content(structured_content)
            if isinstance(result, dict) and result.get("meta") is not None:
                logging.info("MCP tools/call meta for %s: %s", action,
                             json.dumps(result.get("meta"), ensure_ascii=False, default=str))
            yield self._sse_event({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": content_blocks,
                    "structuredContent": structured_content,
                    "isError": is_error,
                },
            })

        cancel_event = threading.Event()
        return StreamingResponseData(
            _stream_call_result(),
            self._build_sse_headers(session_id),
            "text/event-stream",
            cancel_event=cancel_event,
        )

    # ------------------------------------------------------------------
    # Result store (async execution support)
    # ------------------------------------------------------------------

    def store_result(self, request_id: str, result: Any) -> None:
        """Store an execution result so a waiting client can retrieve it."""
        if not request_id:
            logging.warning("Attempted to store result with empty request_id")
            return

        try:
            with self._result_lock:
                # Evict the oldest entry when the cache is full
                if len(self._result_store) >= self.MAX_RESULTS_CACHE:
                    oldest_key: str = next(iter(self._result_store))
                    del self._result_store[oldest_key]
                    self._result_timestamps.pop(oldest_key, None)
                    logging.debug("Cache full — evicted oldest result: %s", oldest_key)

                self._result_store[request_id] = result
                self._result_timestamps[request_id] = time.time()

                # Wake up any thread that is blocked waiting for this result
                event = self._result_events.get(request_id)
                if event and not event.is_set():
                    event.set()
        except Exception:
            logging.exception("Error storing result for request %s", request_id)

    def get_result(self, request_id: str, remove: bool = True) -> Any:
        """Retrieve a stored result by *request_id*.

        Args:
            request_id: The unique identifier of the request.
            remove: If *True*, delete the result from the store after reading.

        Returns:
            The stored result, or ``None`` if not found.
        """
        if not request_id:
            return None

        try:
            with self._result_lock:
                if request_id not in self._result_store:
                    return None

                result = self._result_store[request_id]
                if remove:
                    del self._result_store[request_id]
                    self._result_timestamps.pop(request_id, None)
                return result
        except Exception:
            logging.exception("Error retrieving result for request %s", request_id)
            return None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_and_remove_result(self, request_id: str, timeout: int = 600) -> Any:
        """Block until the result for *request_id* is available or *timeout* elapses.

        The result is removed from the store once consumed.
        """
        if not request_id:
            logging.error("Invalid request_id provided to _get_and_remove_result")
            return None

        try:
            # Fast path: result is already available
            with self._result_lock:
                if request_id in self._result_store:
                    result = self._result_store.pop(request_id, None)
                    self._result_timestamps.pop(request_id, None)
                    logging.info("Result for request %s was immediately available", request_id)
                    return result

                # Register an event so the producer can wake us up
                event = threading.Event()
                self._result_events[request_id] = event

            # Wait outside the lock to reduce contention
            result_ready: bool = event.wait(timeout)

            with self._result_lock:
                if not result_ready:
                    logging.warning("Request %s timed out after %s seconds", request_id, timeout)
                    return None

                result = self._result_store.pop(request_id, None)
                self._result_timestamps.pop(request_id, None)

                if result is not None:
                    logging.info("Http Response for request ID: %s", request_id)
                    logging.info("Result details: %s", result)
                else:
                    logging.warning("Result was set but not found for request %s", request_id)

                return result
        except Exception:
            logging.exception("Error retrieving result for request %s", request_id)
            return None

    def _cleanup_expired_results(self) -> None:
        """Background thread that periodically evicts stale results.

        A result is considered expired when its age exceeds twice the configured
        request timeout.
        """
        while not self._stop_cleanup.is_set():
            try:
                self._stop_cleanup.wait(self.CLEANUP_INTERVAL)
                if self._stop_cleanup.is_set():
                    break

                with self._result_lock:
                    now: float = time.time()
                    max_age: float = 2 * self._timeout
                    expired: list[str] = [
                        req_id
                        for req_id, ts in self._result_timestamps.items()
                        if now - ts > max_age
                    ]

                    for req_id in expired:
                        self._result_store.pop(req_id, None)
                        del self._result_timestamps[req_id]

                    if expired:
                        logging.info("Cleaned up %d expired results", len(expired))
            except Exception:
                logging.exception("Error in cleanup thread")

    # ------------------------------------------------------------------
    # Server lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start the HTTP server on the configured host:port."""
        if self._running:
            logging.warning("HTTP Server is already running")
            return

        try:
            self._httpd = ThreadingHTTPServer((self._host, self._port), HttpRequestHandler)
            server_thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            server_thread.start()
            self._running = True
            logging.info(
                "HTTP Server is serving at http://%s:%d",
                self._host or "localhost",
                self._port,
            )
            if self._metrics is not None and self._metrics_log_interval > 0:
                threading.Thread(target=self._metrics_log_loop, daemon=True).start()
        except Exception:
            logging.exception(
                "Failed to start HTTP Server — no HTTP requests will be handled by this instance."
            )
            self._running = False

    def _metrics_log_loop(self) -> None:
        """Periodically dump a metrics snapshot to log with the ``METRICS `` prefix."""
        while self._running:
            time.sleep(self._metrics_log_interval)
            if not self._running:
                break
            try:
                snap = self._metrics.snapshot()
                logging.info("METRICS %s", json.dumps(snap, ensure_ascii=False, default=str))
            except Exception:
                logging.exception("metrics log loop error")

    def stop(self) -> None:
        """Shut down the HTTP server and release all resources."""
        # Signal the cleanup thread to exit and wait briefly
        self._stop_cleanup.set()
        if self._cleanup_thread.is_alive():
            self._cleanup_thread.join(0.5)

        # Clear all pending results (events are GC'd via WeakValueDictionary)
        with self._result_lock:
            self._result_store.clear()
            self._result_timestamps.clear()

        if self._httpd and self._running:
            self._httpd.shutdown()
            self._shutdown_executor()
            self._running = False
            logging.info("HTTP Server has been stopped.")
