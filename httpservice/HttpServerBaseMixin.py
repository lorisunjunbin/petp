import hmac
import json
import logging
import time
from typing import Any, Optional

from httpservice.auth.OAuth2JwtProvider import build_protected_resource_metadata
from httpservice.handlers.HttpRequestHandler import HttpRequestHandler, RawJsonResponse

_PR_METADATA_PATH = "/.well-known/oauth-protected-resource"


class HttpServerBaseMixin:
    """REST-layer shared logic, extracted from ``HttpServer`` / ``BackgroundHttpServer``.

    Covers stateless handlers that are identical across GUI and Background modes:
      - ``_require_token``         bearer token validation, fail-closed
      - ``_handle_health``         health check
      - ``_handle_mcp_get``        MCP GET (no server-initiated notifications → 204)
      - ``_status_code_for_result`` map result's ``ok`` field to HTTP status

    Requirement: subclasses must expose ``self._token: Optional[str]``.
    """

    def _require_token(self, handler: HttpRequestHandler) -> Optional[tuple]:
        """Validate the bearer token.

        Returns ``None`` on success. On rejection: a ``RawJsonResponse``
        (401, carrying ``WWW-Authenticate``) or an ``(error_dict, status_code)``
        tuple (501 when no auth is configured). Both are returned verbatim by
        every ``if err is not None: return err`` call site.

        Fail-closed semantics: when neither a provider nor ``http_request_token``
        is configured the server refuses every authenticated request with
        501. This prevents a fail-open mode where empty token == public
        RCE on /petp/exec.
        """
        provider = getattr(self, '_auth_provider', None)
        if provider is not None:
            result = provider.validate(handler.headers.get("Authorization", ""))
            if result is not None:
                return self._unauthorized(handler)
            return None
        if not self._token:
            return ({"error": "Server requires http_request_token to be configured"}, 501)
        given = handler.headers.get("Authorization", "")
        prefix = "Bearer "
        if given.startswith(prefix):
            given = given[len(prefix):]
        if not hmac.compare_digest(given, self._token):
            return self._unauthorized(handler)
        return None

    def _base_url(self, handler: HttpRequestHandler) -> str:
        """Reconstruct the externally-visible base URL from request headers.

        Honors reverse-proxy headers (Tailscale Funnel maps /mcp here), so the
        advertised metadata URL matches what the client actually reached.
        """
        host = (handler.headers.get("X-Forwarded-Host")
                or handler.headers.get("Host") or f"localhost:{getattr(self, '_port', '')}")
        scheme = handler.headers.get("X-Forwarded-Proto") or "http"
        return f"{scheme}://{host}"

    def _unauthorized(self, handler: HttpRequestHandler) -> RawJsonResponse:
        """401 carrying a WWW-Authenticate header per the MCP auth spec.

        In oauth2 mode the header points the client at the protected-resource
        metadata endpoint; in static-token mode it advertises bare Bearer.
        """
        www_auth = "Bearer"
        if getattr(self, '_auth_provider', None) is not None:
            metadata_url = self._base_url(handler) + _PR_METADATA_PATH
            www_auth = f'Bearer resource_metadata="{metadata_url}"'
        body = json.dumps({"error": "Unauthorized"})
        return RawJsonResponse(body, {"WWW-Authenticate": www_auth}, status_code=401)

    def _handle_oauth_protected_resource(self, handler: HttpRequestHandler,
                                         params: Optional[dict] = None):
        """RFC 9728 Protected Resource Metadata — public, no token required.

        Clients fetch this (unauthenticated) after a 401 to discover the
        authorization server. Returns 404 in static-token mode (no OAuth).
        """
        metadata = build_protected_resource_metadata(
            getattr(self, '_auth_provider', None), self._base_url(handler)
        )
        if metadata is None:
            return {"error": "Not Found"}, 404
        return metadata

    def _handle_health(self, handler: HttpRequestHandler, params: Optional[dict] = None) -> dict:
        """Health-check endpoint returning ``{"status": "ok", "timestamp": ...}``."""
        logging.debug("_handle_health params: %s", params)
        return {"status": "ok", "timestamp": time.time()}

    def _handle_mcp_get(self, handler: HttpRequestHandler, params: Optional[dict] = None):
        """Handle GET /mcp — SSE stream for server-initiated notifications.

        PETP does not push notifications, so return 204 No Content per MCP spec.
        """
        err = self._require_token(handler)
        if err is not None:
            return err
        return {}, 204

    @staticmethod
    def _status_code_for_result(result: Any) -> int:
        """Map a runtime result dict's ``ok`` field to HTTP status (200 / 500)."""
        if isinstance(result, dict) and "ok" in result:
            return 200 if bool(result.get("ok")) else 500
        return 200
