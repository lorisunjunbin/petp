"""A call that timed out or whose client is gone must stop its run instead of running to the end.

The run only notices between two tasks; it then ends like a manual stop and closes the browsers
it opened. Nothing new is reported to the client: it already has the timeout error, or is gone.
"""
import json
import threading

import pytest

from core.execution import Execution
from core.pipeline import Pipeline
from core.processor import Processor
from core.runtime.BackgroundRuntime import BackgroundRuntime
from core.task import Task
from httpservice.BackgroundHttpServer import BackgroundHttpServer
from httpservice.McpMixin import McpMixin


class _RunsSecondTask(Processor):
    def process(self):
        self.populate_data("second", "ran")


class _IsCancelledWhileRunning(Processor):
    """Its request times out (or its client leaves) while this task is still running."""
    cancel_event = None

    def process(self):
        self.populate_data("first", "ran")
        self.cancel_event.set()


class _OpensBrowserThenIsCancelled(Processor):
    cancel_event = None
    browser = None

    def process(self):
        self.populate_data("chrome", self.browser)
        self.cancel_event.set()


class _Browser:
    __module__ = "selenium.webdriver.chrome"  # what the runtime's driver check looks for

    def __init__(self):
        self.quit_calls = 0

    def quit(self):
        self.quit_calls += 1


@pytest.fixture
def definitions(monkeypatch):
    """Executions are looked up by name here; each task type maps to a processor class."""
    by_name, by_type = {}, {}
    monkeypatch.setattr(Execution, "get_execution", staticmethod(lambda name: by_name.get(name)))
    monkeypatch.setattr(Processor, "get_processor_by_type", staticmethod(lambda prefix: by_type[prefix]()))
    return by_name, by_type


def _define(definitions, name, *tasks):
    by_name, by_type = definitions
    by_name[name] = Execution(execution=name, list=[Task(task_type, "{}") for task_type, _ in tasks], mcp_desc="")
    by_type.update(dict(tasks))


# ---------------------------------------------------------------------------
# runtime
# ---------------------------------------------------------------------------

def test_a_cancelled_run_stops_before_its_next_task(definitions):
    cancel = threading.Event()
    _IsCancelledWhileRunning.cancel_event = cancel
    _define(definitions, "TWO_TASKS", ("FIRST", _IsCancelledWhileRunning), ("SECOND", _RunsSecondTask))
    runtime = BackgroundRuntime(None, ui_policy="skip")

    result = runtime.run_execution("TWO_TASKS", {}, cancel_event=cancel)

    # ended like a manual stop: no special result, only what ran before the cancel
    assert result["ok"] is True and result["error"] is None
    assert result["data"] == {"first": "ran"}


def test_a_cancelled_run_closes_the_browser_it_opened(definitions):
    browser = _Browser()
    cancel = threading.Event()
    _OpensBrowserThenIsCancelled.browser, _OpensBrowserThenIsCancelled.cancel_event = browser, cancel
    _define(definitions, "WITH_BROWSER", ("OPEN", _OpensBrowserThenIsCancelled), ("SECOND", _RunsSecondTask))
    runtime = BackgroundRuntime(None, ui_policy="skip")

    runtime.run_execution("WITH_BROWSER", {}, cancel_event=cancel)

    assert browser.quit_calls == 1


class _TwoStepPipeline:
    pipeline = "TWO_STEPS"
    list = [{"execution": "STEP_A"}, {"execution": "STEP_B"}]

    def load_proper_input(self, execution_def):
        return {}


def test_a_pipeline_stops_after_a_cancelled_step(definitions, monkeypatch):
    cancel = threading.Event()
    _IsCancelledWhileRunning.cancel_event = cancel
    _define(definitions, "STEP_A", ("STEP_A_TASK", _IsCancelledWhileRunning))
    _define(definitions, "STEP_B", ("STEP_B_TASK", _RunsSecondTask))
    monkeypatch.setattr(Pipeline, "get_pipeline", staticmethod(lambda name: _TwoStepPipeline()))
    runtime = BackgroundRuntime(None, ui_policy="skip")

    result = runtime.run_pipeline("TWO_STEPS", {}, cancel_event=cancel)

    assert result["ok"] is True and result["error"] is None
    # the pipeline does not even start the steps after the cancelled one
    assert [step["execution"] for step in result["meta"]["executions"]] == ["STEP_A"]
    assert "second" not in result["data"]


# ---------------------------------------------------------------------------
# MCP layer: the timeout of a tools/call sets the cancel event
# ---------------------------------------------------------------------------

class _Mixin(McpMixin):
    def __init__(self):
        self._PROGRESS_INTERVAL = 0.01
        self._FAST_CHECK_TIMEOUT = 0.01


def test_the_timeout_of_a_plain_call_sets_the_cancel_event():
    cancel, release = threading.Event(), threading.Event()
    try:
        result = _Mixin()._run_with_timeout(lambda: release.wait(5), 0, cancel_event=cancel)
    finally:
        release.set()

    assert result["ok"] is False and "timed out" in result["error"]
    assert cancel.is_set()


def test_the_timeout_of_a_streamed_call_sets_the_cancel_event():
    cancel, release = threading.Event(), threading.Event()
    try:
        events = list(_Mixin()._run_with_progress(lambda: release.wait(5), 0, "DO_X", cancel_event=cancel))
    finally:
        release.set()

    assert events[-1]["ok"] is False and "timed out" in events[-1]["error"]
    assert cancel.is_set()


# ---------------------------------------------------------------------------
# server: the run watches the very event that a timeout / disconnect sets
# ---------------------------------------------------------------------------

class _FakeHandler:
    def __init__(self, accept, auth="Bearer t"):
        self.headers = {"Accept": accept, "Authorization": auth}


class _WaitsToBeCancelledRuntime:
    """Like a real run: only returns once it is told to stop."""

    def __init__(self):
        self.seen = None
        self.stopped = threading.Event()

    def run_execution(self, name, params, progress_queue=None, trace_id=None, apply_output_schema=True,
                      cancel_event=None):
        self.seen = cancel_event
        if cancel_event is not None:
            cancel_event.wait(5)
            self.stopped.set()
        return {"ok": True, "data": {}, "error": None, "meta": {}}

    def get_tools(self):
        return {}


class _NotesTheCancelEventRuntime:
    def __init__(self):
        self.seen = None

    def run_execution(self, name, params, progress_queue=None, trace_id=None, apply_output_schema=True,
                      cancel_event=None):
        self.seen = cancel_event
        return {"ok": True, "data": {"answer": 1}, "error": None, "meta": {}}

    def run_pipeline(self, name, params, progress_queue=None, trace_id=None, cancel_event=None):
        self.seen = cancel_event
        return {"ok": True, "data": {"answer": 1}, "error": None, "meta": {}}

    def get_tools(self):
        return {}


def _server(runtime, timeout=10):
    return BackgroundHttpServer(runtime, port=0, timeout=timeout, token="t", metrics_log_interval_seconds=0)


TOOL_CALL = {"id": 1, "method": "tools/call", "params": {"name": "DO_X", "arguments": {}}}


def test_a_timed_out_tool_call_tells_its_run_to_stop():
    runtime = _WaitsToBeCancelledRuntime()
    server = _server(runtime, timeout=0)

    response = server._handle_mcp(_FakeHandler("application/json"), TOOL_CALL)

    reply = json.loads(response.body)["result"]
    assert reply["isError"] is True and "timed out" in reply["structuredContent"]["error"]
    assert runtime.stopped.wait(5), "the run was never told to stop"


def test_a_streamed_tool_call_run_watches_the_disconnect_event():
    runtime = _NotesTheCancelEventRuntime()
    server = _server(runtime)

    response = server._handle_mcp(_FakeHandler("text/event-stream"), TOOL_CALL)
    list(response.iterator)  # the run only starts once the stream is consumed

    # the handler sets response.cancel_event when the client disconnects mid-stream
    assert runtime.seen is response.cancel_event


def test_a_streamed_exec_run_watches_the_disconnect_event():
    runtime = _NotesTheCancelEventRuntime()
    server = _server(runtime)

    response = server._stream_exec_result("execution", {"execution": "DO_X"})
    list(response.iterator)

    assert runtime.seen is response.cancel_event
