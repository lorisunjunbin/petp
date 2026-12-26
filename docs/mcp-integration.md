# MCP & HTTP API

Full reference for PETP's built-in HTTP server and MCP Tool Server.

---

## Overview

PETP includes a built-in HTTP server on port **8866** that exposes:
- A standard **MCP Tool Server** via Streamable-HTTP
- A REST API for triggering executions and pipelines

---

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/mcp` | GET, POST | MCP Tool Server (Streamable-HTTP, JSON-RPC 2.0) |
| `/.well-known/oauth-protected-resource` | GET | OAuth2 Protected Resource Metadata (RFC 9728), public; 404 in static-token mode |
| `/petp/tools` | GET | List executions exposed as MCP tools |
| `/petp/exec` | POST | Trigger an execution or pipeline |
| `/petp/result?request_id=<id>` | GET | Poll async result |

**Supported MCP methods:** `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`, `resources/list`, `resources/read`, `resources/templates/list` (JSON-RPC 2.0, single or batch).

**Connections:** keep-alive is supported. The headless service closes an idle connection after 120 seconds; a client simply reconnects on its next request.

**Timeouts:** when a `tools/call` exceeds `http_request_timeout`, the client receives the timeout error (`isError: true`) and the server stops the execution before its next task. The same happens when the client of a streamed call disconnects. A task that is already running finishes first.

---

## MCP Client Configuration

**Claude Code / Cursor / any MCP client:**

```json
{
  "mcpServers": {
    "petp": {
      "type": "http",
      "url": "http://localhost:8866/mcp"
    }
  }
}
```

**MCP Inspector:**

Transport Type = **Streamable HTTP**, URL = `http://localhost:8866/mcp`

---

## HTTP API Examples

```bash
# List available tools
curl http://localhost:8866/petp/tools

# Trigger execution (synchronous, wait for result)
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"execution","params":{"execution":"MY_EXEC"},"wait_for_result":"true"}'

# Trigger execution (async, returns request_id)
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"execution","params":{"execution":"MY_EXEC"},"wait_for_result":"false"}'

# Poll async result
curl http://localhost:8866/petp/result?request_id=<id>

# Trigger pipeline
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"pipeline","params":{"pipeline":"DAILY_REPORT"},"wait_for_result":"true"}'
```

---

## Authentication

When `http_request_token` is configured in `petpconfig.yaml`, all API calls require a Bearer token:

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8866/petp/tools
```

### OAuth2 (resource server, RFC 9728 discovery)

Set `auth_mode: oauth2` to validate inbound JWTs locally against a JWKS endpoint instead of the static token:

```yaml
auth_mode: oauth2
oauth2_jwks_url: https://idp.example.com/.well-known/jwks.json
oauth2_audience: petp                    # optional aud check
oauth2_issuer: https://idp.example.com   # optional iss check; also advertised as the authorization server
```

In this mode a `401` carries a `WWW-Authenticate: Bearer resource_metadata="<base>/.well-known/oauth-protected-resource"` header, and the (public) metadata endpoint returns the authorization server list — so a spec-compliant MCP client discovers the IdP and runs the OAuth flow automatically. Reverse-proxy headers (`X-Forwarded-Proto`/`X-Forwarded-Host`, e.g. Tailscale Funnel) are honored when building the advertised URL. In `auth_mode: static` the metadata endpoint returns 404 and the header is a bare `Bearer`.

---

## MCP Tool Schema

An Execution is exposed as an MCP tool when its YAML has `astool: true` and a `mcp_desc` JSON field:

```yaml
astool: true
mcp_desc: '{"desc":"Tool description", "params":["param1","param2"], "outParams":["result"]}'
```

| Field | Description |
|-------|-------------|
| `desc` | Tool description shown to MCP clients |
| `title` | Optional human-readable display name (MCP `tool.title`) |
| `annotations` | Optional MCP hints: `title`, `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` (booleans) |
| `params` | Input parameter names (become `inputSchema` properties) |
| `outParams` | Output field names (become `outputSchema` properties) |

The `mcp_desc.inputSchema` is defined at the **Execution level**. If the first task is `INITIAL_PARAMS`, its keys represent the Execution's external inputs. Use `McpDescEditor` in the GUI to edit the schema visually.

### Multi-modal tool results

`tools/call` returns a text `content` block by default (the serialized structured result). To return images, audio, or file references, a tool populates `data._mcp_content` in the `data_chain` with a spec-shaped content list — it is passed through verbatim as the response `content[]`, and the key is stripped from `structuredContent`:

```python
# inside a processor
self.populate_data("_mcp_content", [
    {"type": "image", "data": "<base64>", "mimeType": "image/png"}
])
```

Each block's `type` must be one of `text`, `image`, `audio`, `resource`, `resource_link`; otherwise the result falls back to text.

---

## MCP File Resources

The project's `mcp_resources/` directory is the resource publication directory. Regular files, including files in subdirectories, ship with the GUI, background application and Docker image. For example:

```text
mcp_resources/
  README.md           → petp://resources/README.md
  docs/guide.md       → petp://resources/docs/guide.md
  examples/input.json → petp://resources/examples/input.json
  images/example.png  → petp://resources/images/example.png
```

Clients discover URIs with `resources/list`, then use `resources/read` without executing a tool:

```json
{"jsonrpc":"2.0","id":1,"method":"resources/list"}
```

```json
{"jsonrpc":"2.0","id":2,"method":"resources/read","params":{"uri":"petp://resources/README.md"}}
```

- The list is sorted by relative path and includes `uri`, `name`, `mimeType` and `size`. All files are returned in one page without `nextCursor`; a supplied cursor returns `-32602`.
- Non-ASCII characters, spaces, `%`, `?` and `#` in filenames are URI-encoded. Use the URIs returned by the list endpoint.
- MIME types are inferred from extensions. Known text types return UTF-8 `text`; binary, unknown types and non-UTF-8 files return a Base64 `blob`, preserving the original bytes. Read results use the `contents` array.
- Static files have no parameterized templates: `resources/templates/list` returns `{"resourceTemplates":[]}`. Initialization advertises `resources: {}` without subscriptions or change notifications.
- Resources reuse `/mcp` Bearer/OAuth2 authentication and JSON/SSE responses. Invalid URI/parameters return `-32602`, missing resources `-32002`, and file access failures `-32603`.
- Reads are restricted to this directory; traversal, absolute paths and symlinks to files outside it cannot expose other directories.
- Use actual files in the publication directory. Builds reject symbolic links before collection, preventing build tools from dereferencing external files into the package.

**Publication scope:** Every file in this directory is available to authenticated clients, including hidden files. Only put content intended for publication here. These are static, versioned resources; macOS `.app` reads the bundled files without copying them into `~/.petp`.

The shared PyInstaller build configuration includes the directory, and Docker ignore rules explicitly preserve its contents. Default Docker builds export Git files: new resources must be tracked/staged first, or use `./build/script/docker_build_bg.sh --dirty`. Each read returns the complete file, so clients must support the resulting response size.

---

## Docker Container Endpoints

When running in Docker, all endpoints above are available. Docker auto-enables headless mode.

```bash
docker run --rm -p 8866:8866 petp-background:amd64-local

# Trigger via HTTP
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"execution","params":{"execution":"MY_EXEC"},"wait_for_result":"true"}'
```
