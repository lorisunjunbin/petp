"""Exercise PETP's client against the real MCP SDK with an in-memory server."""

import asyncio
import json

import httpx2
import pytest

from core.processors.sub.llm.McpClient import McpClient, McpTool


@pytest.fixture
def mcp_client(monkeypatch):
    def make_client(is_error=False):
        def respond(request):
            if request.headers.get('Authorization') != 'Bearer test-token':
                return httpx2.Response(401)
            if request.method == 'GET':
                return httpx2.Response(405)
            if request.method == 'DELETE':
                return httpx2.Response(204)
            payload = json.loads(request.content)
            if 'id' not in payload:
                return httpx2.Response(202)
            method = payload['method']
            if method == 'initialize':
                result = {
                    'protocolVersion': payload['params']['protocolVersion'],
                    'capabilities': {'tools': {}},
                    'serverInfo': {'name': 'test-server', 'version': '1.0'},
                }
            elif method == 'tools/list':
                result = {'tools': [{
                    'name': 'echo', 'description': 'Echo input',
                    'inputSchema': {'type': 'object'},
                }]}
            elif method == 'tools/call':
                text = payload['params']['arguments']['text']
                result = {
                    'content': [{'type': 'text', 'text': text}],
                    'structuredContent': {'text': text},
                    'isError': is_error,
                }
            else:
                return httpx2.Response(400)
            return httpx2.Response(200, json={
                'jsonrpc': '2.0', 'id': payload['id'], 'result': result,
            }, headers={'Mcp-Session-Id': 'test-session'})

        client = McpClient('https://test.invalid/mcp',
                           headers={'Authorization': 'Bearer test-token'})
        monkeypatch.setattr(client, '_create_http_client', lambda: httpx2.AsyncClient(
            headers=client._headers, transport=httpx2.MockTransport(respond)))
        return client
    return make_client


def test_list_tools_with_two_stream_transport(mcp_client):
    assert mcp_client().list_tools() == [
        McpTool('echo', 'Echo input', {'type': 'object'}),
    ]


@pytest.mark.parametrize('is_error', [False, True])
def test_call_tool_preserves_content_and_error(mcp_client, is_error):
    result = mcp_client(is_error).call_tool('echo', {'text': '你好'})
    assert result.content_text == '你好'
    assert result.structured_content == {'text': '你好'}
    assert result.is_error is is_error


def test_authenticated_client_uses_sdk_http_client():
    client = McpClient('https://test.invalid/mcp', headers={'Authorization': 'Bearer test-token'})
    http_client = client._create_http_client()
    try:
        assert isinstance(http_client, httpx2.AsyncClient)
        assert http_client.headers['Authorization'] == 'Bearer test-token'
    finally:
        asyncio.run(http_client.aclose())
