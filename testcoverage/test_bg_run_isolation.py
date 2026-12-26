"""BackgroundRuntime: a run's state must never land on the execution definition another run uses.

Execution.get_execution() serves one shared object per definition in static mode (BG / Docker), so
every run has to keep its state on copies of its own.
"""
import threading

import pytest

from core.execution import Execution
from core.processor import Processor
from core.runtime.BackgroundRuntime import BackgroundRuntime
from core.task import Task


class _WaitsThenStores(Processor):
    """Stands in for a processor that waits first (browser, HTTP, LLM ...) and stores its result afterwards."""

    first_is_inside = None
    second_is_inside = None
    first_is_done = None

    def process(self):
        if self.get_data("who") == "first":
            self.first_is_inside.set()
            assert self.second_is_inside.wait(5)
            self.populate_data("stored_by", "first")
        else:
            self.second_is_inside.set()
            assert self.first_is_done.wait(5)


class _StopsItsExecution(Processor):
    def process(self):
        self.execution.set_should_be_stop(True)


@pytest.fixture
def definition(monkeypatch):
    """The one cached object Execution.get_execution() hands to every run of this execution."""
    shared = Execution(execution="PROBE", list=[Task("PROBE", "{}")], mcp_desc="")
    monkeypatch.setattr(Execution, "get_execution", staticmethod(lambda name: shared))
    _WaitsThenStores.first_is_inside = threading.Event()
    _WaitsThenStores.second_is_inside = threading.Event()
    _WaitsThenStores.first_is_done = threading.Event()
    return shared


def _run_tasks_with(monkeypatch, processor_class):
    monkeypatch.setattr(Processor, "get_processor_by_type", staticmethod(lambda prefix: processor_class()))


def test_two_runs_of_the_same_execution_do_not_see_each_others_data(definition, monkeypatch):
    _run_tasks_with(monkeypatch, _WaitsThenStores)
    runtime = BackgroundRuntime(None, ui_policy="skip")
    results = {}

    def run(key):
        results[key] = runtime.run_execution("PROBE", {"who": key})

    first = threading.Thread(target=run, args=("first",))
    first.start()
    assert _WaitsThenStores.first_is_inside.wait(5), "the first run never reached its task"
    second = threading.Thread(target=run, args=("second",))
    second.start()
    assert _WaitsThenStores.second_is_inside.wait(5), "the second run never reached its task"
    first.join(5)
    _WaitsThenStores.first_is_done.set()
    second.join(5)

    assert results["first"]["ok"], results["first"]["error"]
    assert results["second"]["ok"], results["second"]["error"]
    # the first run stored "first"; the second run never stored anything
    assert results["first"]["data"].get("stored_by") == "first"
    assert "stored_by" not in results["second"]["data"]


def test_a_run_leaves_the_cached_definition_untouched(definition, monkeypatch):
    _run_tasks_with(monkeypatch, _StopsItsExecution)
    definition.list[0].data_chain = {"from": "the definition"}
    runtime = BackgroundRuntime(None, ui_policy="skip")

    runtime.run_execution("PROBE", {})

    assert definition.list[0].data_chain == {"from": "the definition"}
    assert "start" not in vars(definition.list[0])
    assert getattr(definition, "should_be_stop", False) is False
