"""Headless (Docker / BG) HTTP+MCP service: capacity for many connections and cheap per-call overhead."""
import json
import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from httpservice.BackgroundHttpServer import BackgroundHttpServer
from httpservice.handlers.HttpRequestHandler import HttpRequestHandler
from httpservice.McpMixin import McpMixin


class _FakeRuntime:
    def get_tools(self):
        return {}

    def warm_processor_cache(self):
        pass


class _FakeHandler:
    def __init__(self, accept="application/json"):
        self.headers = {"Accept": accept}


class _Mixin(McpMixin):
    """Fresh per-test instance so the class-level normalize cache never leaks."""

    def __init__(self):
        self._normalized_tools_cache_key = None
        self._normalized_tools_cache_val = []


class _Socket:
    def __init__(self):
        self.writes = []

    def write(self, data):
        self.writes.append(data)

    def flush(self):
        pass


def _handler_recording_its_writes():
    """A real request handler without a connection: the header phase is silenced, the streamed
    bytes are recorded instead of being written to a socket."""
    handler = HttpRequestHandler.__new__(HttpRequestHandler)
    handler.wfile = _Socket()
    handler.client_address = ("client", 0)
    handler.send_response = lambda code: None
    handler.send_header = lambda name, value: None
    handler.end_headers = lambda: None
    return handler


def _server(**kwargs):
    return BackgroundHttpServer(_FakeRuntime(), port=0, timeout=10, token="t", metrics_log_interval_seconds=0, **kwargs)


def test_headless_server_is_set_up_for_bursts_of_connections():
    server = _server()
    try:
        server.start()
        handler = server._httpd.RequestHandlerClass

        # stdlib defaults: a listen backlog of 5 (the excess connections of a burst wait for a
        # SYN retransmit), no idle timeout (an idle keep-alive connection holds its thread),
        # Nagle's algorithm on (a streamed frame waits in the kernel before it leaves)
        assert server._httpd.request_queue_size >= 128
        assert handler.timeout is not None
        assert handler.disable_nagle_algorithm is True
    finally:
        server.stop()


def test_async_exec_shares_the_thread_pool_with_mcp_calls():
    server = _server()
    server._executor = ThreadPoolExecutor(max_workers=1)  # one worker for both kinds of request
    pool_is_busy, release, async_ran = threading.Event(), threading.Event(), threading.Event()
    try:
        server._get_executor().submit(lambda: (pool_is_busy.set(), release.wait(5)))
        assert pool_is_busy.wait(5)

        server._submit_async("r1", lambda: (async_ran.set(), {"ok": True, "data": {"answer": 42}})[1])

        assert not async_ran.wait(0.3), "the async request started although the only worker was busy"
        release.set()
        assert async_ran.wait(5)
        assert server.get_result("r1") == {"answer": 42}
    finally:
        release.set()
        server._shutdown_executor()


def test_each_streamed_frame_leaves_in_one_socket_write():
    handler = _handler_recording_its_writes()

    HttpRequestHandler.send_streaming_response(handler, iter(["first", "second"]), status_code=200)

    assert handler.wfile.writes == [b"5\r\nfirst\r\n", b"6\r\nsecond\r\n", b"0\r\n\r\n"]


def test_tools_list_does_not_log_the_whole_catalogue_at_info(caplog):
    tools = {"DO_X": json.dumps({"desc": "do a thing", "params": ["x"]})}

    with caplog.at_level(logging.INFO):
        _Mixin()._mcp_tools_list_response(1, None, tools, _FakeHandler())

    assert not [r for r in caplog.records if "PETP MCP Tools" in r.getMessage()]


def test_tool_output_is_logged_in_full_only_at_debug(caplog):
    rows = {"rows": ["x" * 50 for _ in range(200)]}  # far longer than any sensible log line

    with caplog.at_level(logging.DEBUG):
        _Mixin()._build_tools_call_result("DO_X", {"ok": True, "data": rows}, dict)

    def messages(level):
        return [r.getMessage() for r in caplog.records
                if r.levelno == level and "MCP tools/call output" in r.getMessage()]

    info, debug = messages(logging.INFO), messages(logging.DEBUG)
    assert info and max(len(m) for m in info) <= 2000 + 100
    assert any(len(m) > 2000 + 100 for m in debug)
