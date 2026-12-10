"""MCP file resources: both server routes, transport formats and file boundaries."""

import base64
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from httpservice.BackgroundHttpServer import BackgroundHttpServer
from httpservice.handlers.HttpRequestHandler import RawJsonResponse


def _payload(response):
    if isinstance(response, RawJsonResponse):
        return json.loads(response.body)
    chunks = list(response.iterator)
    return json.loads(chunks[-1].split("data: ", 1)[1])


@pytest.fixture(params=["background", "gui"])
def server(request):
    server_cls = BackgroundHttpServer
    if request.param == "gui":
        pytest.importorskip("wx")
        from httpservice.HttpServer import HttpServer
        server_cls = HttpServer
    srv = server_cls.__new__(server_cls)
    srv._token = "test-token"
    srv._auth_provider = None
    return srv


@pytest.fixture(params=["application/json", "text/event-stream"])
def handler(request):
    return SimpleNamespace(headers={
        "Accept": request.param,
        "Authorization": "Bearer test-token",
        "Mcp-Session-Id": "resource-session",
    })


@pytest.fixture
def resource_dir(tmp_path, monkeypatch):
    root = tmp_path / "mcp_resources"
    root.mkdir()
    # PyInstaller exposes the data directory here; startup cwd is irrelevant.
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    (root / "docs").mkdir()
    (root / "docs" / "guide.md").write_text("# 使用说明\n", encoding="utf-8")
    (root / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    return root


def _call(server, handler, method, params=None):
    request = {"jsonrpc": "2.0", "id": 7, "method": method}
    if params is not None:
        request["params"] = params
    response = server._handle_mcp(handler, request)
    assert response.status_code == 200
    result = _payload(response)
    assert result["id"] == 7
    assert result["jsonrpc"] == "2.0"
    return result


def test_initialize_advertises_only_supported_resource_capabilities(server, handler):
    caps = _call(server, handler, "initialize")["result"]["capabilities"]
    assert "resources" in caps
    assert not caps["resources"].get("subscribe", False)
    assert not caps["resources"].get("listChanged", False)
    assert "tools" in caps


def test_lists_nested_files_and_preserves_session(server, handler, resource_dir):
    response = server._handle_mcp(handler, {"jsonrpc": "2.0", "id": 1,
                                            "method": "resources/list"})
    assert response.headers["mcp-session-id"] == "resource-session"
    result = _payload(response)["result"]
    assert result == {"resources": [
        {"uri": "petp://resources/docs/guide.md", "name": "docs/guide.md",
         "mimeType": "text/markdown", "size": len("# 使用说明\n".encode())},
        {"uri": "petp://resources/image.png", "name": "image.png",
         "mimeType": "image/png", "size": 8},
    ]}


def test_reads_utf8_text(server, handler, resource_dir):
    result = _call(server, handler, "resources/read",
                   {"uri": "petp://resources/docs/guide.md"})["result"]
    assert result == {"contents": [{
        "uri": "petp://resources/docs/guide.md",
        "mimeType": "text/markdown", "text": "# 使用说明\n",
    }]}


@pytest.mark.parametrize("filename, data, mime", [
    ("image.png", b"\x89PNG\r\n\x1a\n", "image/png"),
    ("old.txt", "中文".encode("gbk"), "text/plain"),
    ("binary.bin", b"\x00\x01\x02", "application/octet-stream"),
    ("ascii.pdf", b"%PDF-1.0", "application/pdf"),
])
def test_reads_binary_losslessly(server, handler, resource_dir, filename, data, mime):
    (resource_dir / filename).write_bytes(data)
    content = _call(server, handler, "resources/read",
                    {"uri": "petp://resources/" + filename})["result"]["contents"][0]
    assert content["mimeType"] == mime
    assert base64.b64decode(content["blob"], validate=True) == data
    assert "text" not in content


def test_special_filename_round_trip(server, handler, resource_dir):
    name = "中文 %2e%2e?#.json"
    (resource_dir / name).write_text('{"answer": 42}', encoding="utf-8")
    listed = _call(server, handler, "resources/list")["result"]["resources"]
    resource = next(item for item in listed if item["name"] == name)
    assert resource["uri"] == "petp://resources/%E4%B8%AD%E6%96%87%20%252e%252e%3F%23.json"
    content = _call(server, handler, "resources/read",
                    {"uri": resource["uri"]})["result"]["contents"][0]
    assert content["text"] == '{"answer": 42}'
    assert content["mimeType"] == "application/json"


def test_static_files_have_no_templates(server, handler, resource_dir):
    assert _call(server, handler, "resources/templates/list")["result"] == {
        "resourceTemplates": []}


@pytest.mark.parametrize("method", ["resources/list", "resources/templates/list"])
def test_invalid_cursor_rejected(server, handler, resource_dir, method):
    result = _call(server, handler, method, {"cursor": "unissued-cursor"})
    assert result["error"]["code"] == -32602


@pytest.mark.parametrize("method", ["resources/list", "resources/read",
                                   "resources/templates/list"])
@pytest.mark.parametrize("params", [[], "invalid", 1, None])
def test_invalid_params_object(server, handler, method, params):
    result = _payload(server._handle_mcp(handler, {
        "jsonrpc": "2.0", "id": 7, "method": method, "params": params}))
    assert result["error"]["code"] == -32602


@pytest.mark.parametrize("uri", [
    None, 123, "", "file:///etc/passwd", "petp://other/docs/guide.md",
    "petp://resources/../outside.txt", "petp://resources/%2e%2e/outside.txt",
    "petp://resources/%2Fetc/passwd", "petp://resources/docs/guide.md?x=1",
    "petp://resources/docs/guide.md#fragment", "petp://resources/%00.txt",
    "petp://resources/%ZZ.txt", "petp://resources/%FF.txt",
    "petp://resources/a\nb.txt",
])
def test_invalid_uri_and_traversal_rejected(server, handler, resource_dir, uri):
    (resource_dir.parent / "outside.txt").write_text("private")
    result = _call(server, handler, "resources/read", {"uri": uri})
    assert result["error"]["code"] == -32602
    assert "private" not in json.dumps(result)


@pytest.mark.parametrize("uri", ["petp://resources/C:/Windows/file",
                                "petp://resources/docs%5C..%5Coutside.txt"])
def test_windows_paths_cannot_escape(server, handler, resource_dir, uri):
    result = _call(server, handler, "resources/read", {"uri": uri})
    assert result["error"]["code"] in (-32602, -32002)


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX filenames")
@pytest.mark.parametrize("name", ["report:2026.txt", "a\\b.txt", "a\nb.txt"])
def test_posix_filename_round_trip(tmp_path, name):
    from httpservice.McpResources import McpResources

    (tmp_path / name).write_text("published", encoding="utf-8")
    resources = McpResources(tmp_path)
    listed = resources.list_resources()
    assert len(listed) == 1
    assert resources.read_resource(listed[0]["uri"])["text"] == "published"


@pytest.mark.parametrize("path", ["missing.txt", "docs"])
def test_missing_resource_and_directory(server, handler, resource_dir, path):
    uri = "petp://resources/" + path
    result = _call(server, handler, "resources/read", {"uri": uri})
    assert result["error"] == {"code": -32002, "message": "Resource not found",
                               "data": {"uri": uri}}


def test_empty_or_absent_directory(server, handler, tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert _call(server, handler, "resources/list")["result"] == {"resources": []}
    (tmp_path / "mcp_resources").mkdir()
    assert _call(server, handler, "resources/list")["result"] == {"resources": []}


@pytest.mark.skipif(sys.platform == "win32", reason="Requires symlink privileges")
def test_symlink_escape_hidden_from_list_and_read(server, handler, resource_dir):
    outside = resource_dir.parent / "mcp_resources_private"
    outside.mkdir()
    (outside / "secret.txt").write_text("private")
    (resource_dir / "link.txt").symlink_to(outside / "secret.txt")
    (resource_dir / "linked").symlink_to(outside, target_is_directory=True)
    listed = _call(server, handler, "resources/list")["result"]["resources"]
    assert len(listed) == 2
    for uri in ["petp://resources/link.txt", "petp://resources/linked/secret.txt"]:
        assert _call(server, handler, "resources/read", {"uri": uri})["error"]["code"] == -32002


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="Requires POSIX FIFO")
def test_non_regular_file_not_published(server, handler, resource_dir):
    os.mkfifo(resource_dir / "pipe")
    listed = _call(server, handler, "resources/list")["result"]["resources"]
    assert len(listed) == 2
    result = _call(server, handler, "resources/read", {"uri": "petp://resources/pipe"})
    assert result["error"]["code"] == -32002


def test_read_error_does_not_leak_server_path(server, handler, resource_dir, monkeypatch):
    def denied(_):
        raise PermissionError(str(resource_dir / "docs/guide.md"))
    monkeypatch.setattr(Path, "read_bytes", denied)
    result = _call(server, handler, "resources/read",
                   {"uri": "petp://resources/docs/guide.md"})
    assert result["error"]["code"] == -32603
    assert str(resource_dir) not in json.dumps(result)


@pytest.mark.parametrize("method", ["resources/list", "resources/read",
                                   "resources/templates/list"])
def test_resources_require_authentication(server, handler, resource_dir, method):
    handler.headers["Authorization"] = "Bearer wrong"
    response = server._handle_mcp(handler, {"jsonrpc": "2.0", "id": 1,
                                            "method": method})
    assert response.status_code == 401


def test_batch_resources_preserves_results(server, handler, resource_dir):
    response = server._handle_mcp(handler, {"_batch": [
        {"jsonrpc": "2.0", "id": 1, "method": "resources/list"},
        {"jsonrpc": "2.0", "id": 2, "method": "resources/read",
         "params": {"uri": "petp://resources/docs/guide.md"}},
    ]})
    result = _payload(response)
    assert [item["id"] for item in result] == [1, 2]
    assert len(result[0]["result"]["resources"]) == 2
    assert result[1]["result"]["contents"][0]["text"] == "# 使用说明\n"


def test_source_resources_do_not_depend_on_working_directory(tmp_path, monkeypatch):
    from httpservice.McpResources import McpResources

    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    monkeypatch.chdir(tmp_path)
    assert McpResources().root == Path(__file__).resolve().parents[1] / "mcp_resources"


def test_build_copies_resources_to_distribution_and_mac_bundle(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "build"))
    import build_common

    monkeypatch.chdir(tmp_path)
    source = tmp_path / "mcp_resources" / "docs"
    source.mkdir(parents=True)
    (source / "guide.md").write_text("published", encoding="utf-8")
    directories = [path for path in build_common.COPY_DIRS_COMMON if path == "mcp_resources"]
    build_common.copy_folder_to_dist(directories, "PETP")
    assert (tmp_path / "dist/PETP/mcp_resources/docs/guide.md").read_text() == "published"

    bundle = tmp_path / "dist/PETP.app/Contents/Resources"
    bundle.mkdir(parents=True)
    monkeypatch.setattr(sys, "platform", "darwin")
    build_common.copy_folder_to_app_bundle(directories, "PETP")
    assert (bundle / "mcp_resources/docs/guide.md").read_text() == "published"


@pytest.mark.skipif(sys.platform == "win32", reason="Requires symlink privileges")
@pytest.mark.parametrize("destination", ["distribution", "app"])
@pytest.mark.parametrize("link_location", ["file", "root"])
def test_packaging_rejects_external_symlinks(tmp_path, monkeypatch, destination, link_location):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "build"))
    import build_common

    monkeypatch.chdir(tmp_path)
    source = tmp_path / ("mcp_resources" if destination == "distribution"
                         else "dist/PETP/mcp_resources")
    source.mkdir(parents=True)
    secret = tmp_path / "private.txt"
    secret.write_text("private")
    if link_location == "file":
        (source / "link.txt").symlink_to(secret)
    else:
        source.rmdir()
        private_dir = tmp_path / "private"
        private_dir.mkdir()
        secret.rename(private_dir / "secret.txt")
        source.symlink_to(private_dir, target_is_directory=True)
    with pytest.raises(ValueError, match="Symbolic links"):
        if destination == "distribution":
            build_common.copy_folder_to_dist(["mcp_resources"], "PETP")
        else:
            (tmp_path / "dist/PETP.app/Contents/Resources").mkdir(parents=True)
            monkeypatch.setattr(sys, "platform", "darwin")
            build_common.copy_folder_to_app_bundle(["mcp_resources"], "PETP")
