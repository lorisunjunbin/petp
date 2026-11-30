"""Tests for MCP Tools feature completeness (protocol 2025-11-25).

Covers the tools surface additions:
  - tool.title            (2025-06-18 human-readable display name)
  - tool.annotations      (readOnly/destructive/idempotent/openWorld hints)
  - tools/list pagination  (accepts a cursor, returns full list, no nextCursor)
  - multi-modal content    (data._mcp_content -> content[] passthrough)
  - _mcp_content stripped from structuredContent

Run: pytest testcoverage/test_mcp_tools.py -v
"""

import json

from httpservice.McpMixin import McpMixin


class _FakeHandler:
    def __init__(self, headers=None):
        self.headers = headers or {}


class _Mixin(McpMixin):
    """Fresh per-test instance so the class-level normalize cache never leaks."""
    def __init__(self):
        self._normalized_tools_cache_key = None
        self._normalized_tools_cache_val = []


def _tool(**extra) -> str:
    d = {"desc": "do a thing", "params": ["x"]}
    d.update(extra)
    return json.dumps(d)


# ---------------------------------------------------------------------------
# tool.title
# ---------------------------------------------------------------------------

class TestToolTitle:

    def test_title_forwarded_when_present(self):
        tools = _Mixin()._normalize_tools({"DO_X": _tool(title="Do X Nicely")})
        assert tools[0]["title"] == "Do X Nicely"

    def test_title_absent_when_blank_or_missing(self):
        tools = _Mixin()._normalize_tools({"DO_X": _tool(), "DO_Y": _tool(title="  ")})
        assert "title" not in tools[0]
        assert "title" not in tools[1]


# ---------------------------------------------------------------------------
# tool.annotations
# ---------------------------------------------------------------------------

class TestToolAnnotations:

    def test_hints_and_title_forwarded(self):
        ann = {"title": "Reader", "readOnlyHint": True, "openWorldHint": False}
        tools = _Mixin()._normalize_tools({"DO_X": _tool(annotations=ann)})
        got = tools[0]["annotations"]
        assert got == {"title": "Reader", "readOnlyHint": True, "openWorldHint": False}

    def test_absent_when_no_annotations(self):
        tools = _Mixin()._normalize_tools({"DO_X": _tool()})
        assert "annotations" not in tools[0]

    def test_illtyped_hints_dropped(self):
        ann = {"readOnlyHint": "yes", "destructiveHint": 1, "idempotentHint": True}
        tools = _Mixin()._normalize_tools({"DO_X": _tool(annotations=ann)})
        # only the real boolean survives
        assert tools[0]["annotations"] == {"idempotentHint": True}


# ---------------------------------------------------------------------------
# tools/list pagination compliance (cursor accepted, no nextCursor, full list)
# ---------------------------------------------------------------------------

class TestListPagination:

    def test_full_list_no_next_cursor(self):
        m = _Mixin()
        resp = m._mcp_tools_list_response(1, None, {"A": _tool(), "B": _tool()},
                                          _FakeHandler())
        payload = json.loads(resp.body)
        assert len(payload["result"]["tools"]) == 2
        assert "nextCursor" not in payload["result"]


# ---------------------------------------------------------------------------
# multi-modal content
# ---------------------------------------------------------------------------

class TestMultiModalContent:

    def test_mcp_content_passthrough(self):
        blocks = [{"type": "image", "data": "abc", "mimeType": "image/png"}]
        raw = {"ok": True, "data": {"_mcp_content": blocks, "foo": "bar"}}
        out = _Mixin()._build_content_blocks("DO_X", raw, {"foo": "bar"}, is_error=False)
        assert out == blocks

    def test_falls_back_to_text_without_mcp_content(self):
        raw = {"ok": True, "data": {"foo": "bar"}}
        out = _Mixin()._build_content_blocks("DO_X", raw, {"foo": "bar"}, is_error=False)
        assert out[0]["type"] == "text"
        assert "DO_X" in out[0]["text"]

    def test_invalid_content_type_falls_back_to_text(self):
        raw = {"ok": True, "data": {"_mcp_content": [{"type": "bogus"}]}}
        out = _Mixin()._build_content_blocks("DO_X", raw, {}, is_error=False)
        assert out[0]["type"] == "text"

    def test_error_ignores_mcp_content(self):
        raw = {"ok": False, "error": "boom",
               "data": {"_mcp_content": [{"type": "image", "data": "x"}]}}
        out = _Mixin()._build_content_blocks("DO_X", raw, {"error": "boom"}, is_error=True)
        assert out[0]["type"] == "text"
        assert "boom" in out[0]["text"]

    def test_strip_mcp_content_from_structured(self):
        stripped = _Mixin()._strip_mcp_content({"_mcp_content": [1], "keep": 2})
        assert stripped == {"keep": 2}
