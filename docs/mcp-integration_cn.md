# MCP 与 HTTP API

PETP 内置 HTTP 服务器和 MCP 工具服务器的完整参考。

---

## 概述

PETP 内置的 HTTP 服务器运行在端口 **8866**，提供：
- 标准 **MCP 工具服务器**（Streamable-HTTP）
- REST API，用于触发 Execution 和 Pipeline

---

## 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/mcp` | GET, POST | MCP 工具服务器（Streamable-HTTP，JSON-RPC 2.0） |
| `/.well-known/oauth-protected-resource` | GET | OAuth2 受保护资源元数据（RFC 9728），公开；静态令牌模式下返回 404 |
| `/petp/tools` | GET | 列出暴露为 MCP 工具的 Execution |
| `/petp/exec` | POST | 触发 Execution 或 Pipeline |
| `/petp/result?request_id=<id>` | GET | 轮询异步结果 |

**支持的 MCP 方法：** `initialize`、`notifications/initialized`、`ping`、`tools/list`、`tools/call`、`resources/list`、`resources/read`、`resources/templates/list`（JSON-RPC 2.0，支持单条或批量）。

**连接：** 支持 keep-alive。无头服务会在连接空闲 120 秒后将其关闭，客户端在下次请求时重新连接即可。

**超时：** `tools/call` 超过 `http_request_timeout` 时，客户端收到超时错误（`isError: true`），服务端会在下一个任务前停下这次执行。流式调用的客户端断开时也是如此。正在执行中的任务会先跑完。

---

## MCP 客户端配置

**Claude Code / Cursor / 任何 MCP 客户端：**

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

**MCP Inspector：**

Transport Type = **Streamable HTTP**，URL = `http://localhost:8866/mcp`

---

## HTTP API 示例

```bash
# 列出可用工具
curl http://localhost:8866/petp/tools

# 触发 Execution（同步，等待结果）
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"execution","params":{"execution":"MY_EXEC"},"wait_for_result":"true"}'

# 触发 Execution（异步，返回 request_id）
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"execution","params":{"execution":"MY_EXEC"},"wait_for_result":"false"}'

# 轮询异步结果
curl http://localhost:8866/petp/result?request_id=<id>

# 触发 Pipeline
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"pipeline","params":{"pipeline":"DAILY_REPORT"},"wait_for_result":"true"}'
```

---

## 认证

当 `petpconfig.yaml` 中配置了 `http_request_token` 时，所有 API 调用需要 Bearer 令牌：

```bash
curl -H "Authorization: Bearer <token>" http://localhost:8866/petp/tools
```

### OAuth2（资源服务器，RFC 9728 发现）

设置 `auth_mode: oauth2` 后，PETP 在本地通过 JWKS 端点校验 JWT，替代静态令牌：

```yaml
auth_mode: oauth2
oauth2_jwks_url: https://idp.example.com/.well-known/jwks.json
oauth2_audience: petp                    # 可选 aud 校验
oauth2_issuer: https://idp.example.com   # 可选 iss 校验；同时作为对外声明的授权服务器
```

此模式下，`401` 响应会携带 `WWW-Authenticate: Bearer resource_metadata="<base>/.well-known/oauth-protected-resource"` 头，而（公开的）元数据端点返回授权服务器列表——符合规范的 MCP 客户端据此自动发现 IdP 并执行 OAuth 流程。构造对外 URL 时会识别反向代理头（`X-Forwarded-Proto`/`X-Forwarded-Host`，如 Tailscale Funnel）。`auth_mode: static` 下元数据端点返回 404，头为裸 `Bearer`。

---

## MCP 工具 Schema

当 Execution 的 YAML 中设置 `astool: true` 和 `mcp_desc` JSON 字段时，该 Execution 会作为 MCP 工具暴露：

```yaml
astool: true
mcp_desc: '{"desc":"工具描述", "params":["param1","param2"], "outParams":["result"]}'
```

| 字段 | 说明 |
|------|------|
| `desc` | 工具描述，展示给 MCP 客户端 |
| `title` | 可选的人类可读显示名（MCP `tool.title`） |
| `annotations` | 可选 MCP 提示：`title`、`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint`（布尔） |
| `params` | 输入参数名（成为 `inputSchema` 属性） |
| `outParams` | 输出字段名（成为 `outputSchema` 属性） |

`mcp_desc.inputSchema` 定义在 **Execution 级别**。如果第一个任务是 `INITIAL_PARAMS`，其键代表 Execution 的外部输入。可在 GUI 中使用 `McpDescEditor` 可视化编辑 Schema。

### 多模态工具结果

`tools/call` 默认返回一个文本 `content` 块（序列化后的结构化结果）。若要返回图片、音频或文件引用，工具可在 `data_chain` 中写入 `data._mcp_content`（符合规范的 content 列表）——它会被原样作为响应 `content[]` 透传，并从 `structuredContent` 中剔除该键：

```python
# 在处理器内部
self.populate_data("_mcp_content", [
    {"type": "image", "data": "<base64>", "mimeType": "image/png"}
])
```

每个块的 `type` 必须是 `text`、`image`、`audio`、`resource`、`resource_link` 之一；否则结果回退为文本。

---

## MCP 文件资源

项目根目录下的 `mcp_resources/` 是资源发布目录。普通文件及子目录随 GUI、后台程序和 Docker 镜像发布，并可通过 MCP 读取。例如：

```text
mcp_resources/
  README.md           → petp://resources/README.md
  docs/guide.md       → petp://resources/docs/guide.md
  examples/input.json → petp://resources/examples/input.json
  images/example.png  → petp://resources/images/example.png
```

客户端先调用 `resources/list` 获取 URI，再调用 `resources/read`，无需执行工具：

```json
{"jsonrpc":"2.0","id":1,"method":"resources/list"}
```

```json
{"jsonrpc":"2.0","id":2,"method":"resources/read","params":{"uri":"petp://resources/README.md"}}
```

- 列表按相对路径排序，包含 `uri`、`name`、`mimeType`、`size`，一次返回全部文件，没有 `nextCursor`。传入 cursor 返回 `-32602`。
- 文件名中的中文、空格、`%`、`?`、`#` 等字符按 URI 编码；建议直接使用列表返回的 URI。
- 通过扩展名识别 MIME 类型。已知文本类型使用 UTF-8 `text`；二进制、未知类型或无法按 UTF-8 解码的文件使用 Base64 `blob`，保持原始字节。读取结果在 `contents` 数组中。
- 静态文件没有参数化模板，`resources/templates/list` 返回 `{"resourceTemplates":[]}`。初始化声明 `resources: {}`，不支持订阅和变更通知。
- 资源接口复用 `/mcp` 的 Bearer/OAuth2 认证及 JSON/SSE 响应。URI 和路径参数非法返回 `-32602`，资源不存在返回 `-32002`，文件访问失败返回 `-32603`。
- 文件只能从专用目录读取，不能通过 `..`、绝对路径或指向目录外的符号链接访问其他目录。
- 发布目录应使用实际文件。打包前拒绝符号链接，防止打包工具跟随链接将目录外内容复制进发布包。

**发布范围：** 目录内的文件都向已认证客户端公开，包括隐藏文件；不要放入不希望发布的配置或凭据。资源按随版本发布的静态数据处理，macOS `.app` 直接使用包内资源，不复制到 `~/.petp`。

PyInstaller 的公共打包清单会收集该目录；Docker 的忽略规则明确保留其全部内容。默认 Docker 构建使用 Git 导出：新增资源需先纳入版本管理（至少暂存），或使用 `./build/script/docker_build_bg.sh --dirty`。文件在一次读取中完整返回，客户端需能够接收相应大小的响应。

---

## Docker 容器端点

在 Docker 中运行时，以上所有端点均可用。Docker 自动启用无头模式。

```bash
docker run --rm -p 8866:8866 petp-background:amd64-local

# 通过 HTTP 触发
curl -X POST http://localhost:8866/petp/exec \
  -H "Content-Type: application/json" \
  -d '{"action":"execution","params":{"execution":"MY_EXEC"},"wait_for_result":"true"}'
```
