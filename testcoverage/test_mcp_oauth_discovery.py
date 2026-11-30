"""Tests for MCP OAuth2 discovery compliance (RFC 9728 + MCP auth spec).

Covers the resource-server discovery surface added for full MCP support:
  - build_protected_resource_metadata()      — static None / oauth2 shape
  - HttpServerBaseMixin._unauthorized()        — 401 + WWW-Authenticate header
  - HttpServerBaseMixin._handle_oauth_protected_resource() — 404 static / 200 oauth2
  - McpMixin._mcp_ping_response()              — empty result
  - tools/call business failure                — isError + structuredContent.error

Run: pytest testcoverage/test_mcp_oauth_discovery.py -v
"""

import json

from httpservice.auth.OAuth2JwtProvider import (
    OAuth2JwtProvider,
    build_protected_resource_metadata,
)
from httpservice.HttpServerBaseMixin import HttpServerBaseMixin
from httpservice.McpMixin import McpMixin
from httpservice.handlers.HttpRequestHandler import RawJsonResponse, StreamingResponseData


# ---------------------------------------------------------------------------
# Stubs
# ---------------------------------------------------------------------------

class _FakeHandler:
    def __init__(self, headers=None):
        self.headers = headers or {}


class _FakeProvider:
    """Stand-in for OAuth2JwtProvider without a real JWKS round-trip."""

    def __init__(self, issuer=None, audience=None, valid=False):
        self._issuer = issuer
        self._audience = audience
        self._valid = valid

    def validate(self, auth_header):
        return None if self._valid else ({"error": "Unauthorized"}, 401)


class _Server(HttpServerBaseMixin, McpMixin):
    def __init__(self, auth_provider=None, token=None, port=8866):
        self._auth_provider = auth_provider
        self._token = token
        self._port = port


# ---------------------------------------------------------------------------
# build_protected_resource_metadata
# ---------------------------------------------------------------------------

class TestProtectedResourceMetadata:

    def test_static_mode_returns_none(self):
        assert build_protected_resource_metadata(None, "http://x") is None

    def test_oauth2_includes_authorization_servers(self):
        provider = _FakeProvider(issuer="https://idp.example.com", audience="petp")
        md = build_protected_resource_metadata(provider, "http://host:8866")
        assert md["resource"] == "petp"
        assert md["authorization_servers"] == ["https://idp.example.com"]
        assert md["bearer_methods_supported"] == ["header"]

    def test_issuer_absent_omits_authorization_servers(self):
        provider = _FakeProvider(issuer=None, audience=None)
        md = build_protected_resource_metadata(provider, "http://host:8866")
        assert "authorization_servers" not in md
        # resource falls back to base_url when no audience configured
        assert md["resource"] == "http://host:8866"


# ---------------------------------------------------------------------------
# _unauthorized — 401 + WWW-Authenticate
# ---------------------------------------------------------------------------

class TestUnauthorized:

    def test_oauth_mode_points_at_metadata(self):
        provider = _FakeProvider(issuer="https://idp.example.com")
        srv = _Server(auth_provider=provider)
        handler = _FakeHandler({"Host": "mcp.example.com"})
        resp = srv._unauthorized(handler)
        assert isinstance(resp, RawJsonResponse)
        assert resp.status_code == 401
        www = resp.headers["WWW-Authenticate"]
        assert www.startswith("Bearer resource_metadata=")
        assert "/.well-known/oauth-protected-resource" in www
        assert "mcp.example.com" in www

    def test_static_mode_bare_bearer(self):
        srv = _Server(token="secret")
        resp = srv._unauthorized(_FakeHandler({"Host": "h:8866"}))
        assert resp.headers["WWW-Authenticate"] == "Bearer"
        assert json.loads(resp.body) == {"error": "Unauthorized"}

    def test_forwarded_proto_honored(self):
        srv = _Server(auth_provider=_FakeProvider(issuer="https://idp"))
        handler = _FakeHandler({
            "X-Forwarded-Host": "funnel.ts.net",
            "X-Forwarded-Proto": "https",
        })
        www = srv._unauthorized(handler).headers["WWW-Authenticate"]
        assert "https://funnel.ts.net/.well-known/oauth-protected-resource" in www


# ---------------------------------------------------------------------------
# _require_token wiring — bad token path returns the 401 RawJsonResponse
# ---------------------------------------------------------------------------

class TestRequireTokenWiring:

    def test_provider_reject_returns_raw_json_401(self):
        srv = _Server(auth_provider=_FakeProvider(valid=False, issuer="https://idp"))
        err = srv._require_token(_FakeHandler({"Authorization": "Bearer bad"}))
        assert isinstance(err, RawJsonResponse)
        assert err.status_code == 401
        assert "WWW-Authenticate" in err.headers

    def test_provider_accept_returns_none(self):
        srv = _Server(auth_provider=_FakeProvider(valid=True))
        assert srv._require_token(_FakeHandler()) is None

    def test_static_bad_token_returns_raw_json_401(self):
        srv = _Server(token="secret")
        err = srv._require_token(_FakeHandler({"Authorization": "Bearer wrong"}))
        assert isinstance(err, RawJsonResponse)
        assert err.status_code == 401

    def test_static_good_token_returns_none(self):
        srv = _Server(token="secret")
        assert srv._require_token(_FakeHandler({"Authorization": "Bearer secret"})) is None

    def test_no_token_no_provider_returns_501(self):
        srv = _Server()
        err = srv._require_token(_FakeHandler())
        assert isinstance(err, tuple) and err[1] == 501


# ---------------------------------------------------------------------------
# _handle_oauth_protected_resource endpoint
# ---------------------------------------------------------------------------

class TestMetadataEndpoint:

    def test_static_mode_404(self):
        srv = _Server(token="secret")
        result = srv._handle_oauth_protected_resource(_FakeHandler({"Host": "h"}))
        assert isinstance(result, tuple) and result[1] == 404

    def test_oauth2_mode_returns_metadata_dict(self):
        srv = _Server(auth_provider=_FakeProvider(issuer="https://idp", audience="petp"))
        result = srv._handle_oauth_protected_resource(_FakeHandler({"Host": "h"}))
        assert result["authorization_servers"] == ["https://idp"]


# ---------------------------------------------------------------------------
# _mcp_ping_response
# ---------------------------------------------------------------------------

class TestPing:

    def test_ping_empty_result(self):
        srv = _Server()
        resp = srv._mcp_ping_response(7, None, _FakeHandler())
        # No SSE Accept header -> RawJsonResponse
        assert isinstance(resp, RawJsonResponse)
        payload = json.loads(resp.body)
        assert payload == {"jsonrpc": "2.0", "id": 7, "result": {}}


# ---------------------------------------------------------------------------
# tools/call failure shape (locks current compliant behavior)
# ---------------------------------------------------------------------------

class TestToolsCallErrorShape:

    def test_business_failure_is_error_and_structured_error(self):
        srv = _Server()
        raw = {"ok": False, "error": "boom"}
        client_result, structured = srv._build_tools_call_result(
            "DO_X", raw, lambda: {}
        )
        assert structured == {"error": "boom"}
        assert srv._is_mcp_error_result(raw) is True
