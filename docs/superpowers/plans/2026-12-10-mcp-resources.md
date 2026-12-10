# MCP Resources Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement the tasks below.

**Goal:** 将 `mcp_resources/` 中的发布文件作为 MCP 静态资源开放。

**Architecture:** `httpservice/McpResources.py` 负责文件路径、元数据和读取；`McpMixin` 负责协议响应，GUI/BG 路由复用。打包系统收集目录，使用标准库实现。

**Tech Stack:** Python 标准库、现有 HTTP 服务、pytest。

**Spec:** `docs/superpowers/specs/2026-12-10-mcp-resources-design.md`

## Global Constraints

- 不修改用户配置和 Execution YAML；不自动提交；不新增依赖。
- 只发布专用目录，使用既有 MCP 认证；静态资源不支持订阅。

## Review Focus

- URL 编码的中文、空格、百分号、问号和片段字符须往返读取。
- 跨平台目录穿越和符号链接不能读取目录外内容。
- frozen 路径不依赖启动目录，不与用户数据目录混淆。
- 二进制和非 UTF-8 内容无损返回，文件读取失败成为标准错误。
- JSON/SSE 与现有批量路由均能携带 resources 响应。

### Task 1: 文件资源与协议

**Files:** 新建 `httpservice/McpResources.py`、`testcoverage/test_mcp_resources.py`；修改 `McpMixin.py`、`HttpServer.py`、`BackgroundHttpServer.py`。

**Interfaces:** `McpResources(root=None).list_resources() -> list[dict]`、`read_resource(uri) -> dict`；`McpMixin._mcp_resources(handler, payload)` 复用 `_mcp_response`。

- [x] 先编写覆盖 spec 的临时文件与真实服务器路由测试。
- [x] 运行 `python -m pytest testcoverage/test_mcp_resources.py -q`，确认缺失资源能力导致失败。
- [x] 实现目录约束、读取和三个方法，初始化加入 resources 能力。
- [x] 修复现有批量响应提取对 RawJsonResponse 的遗漏，使资源 JSON 请求可进入批量响应。
- [x] 运行资源和既有 MCP 测试，预期全部通过。

### Task 2: 打包与说明

**Files:** `build/build_common.py`、`build/script/docker_build_bg.sh`、`Dockerfile`、`.dockerignore`、`mcp_resources/README.md`、`docs/mcp-integration*.md`、`testcoverage/petp_http_endpoints.http`。

**Interfaces:** 打包数据位于 `mcp_resources/`；使用 Task 1 中的文件提供器读取。

- [x] 测试 frozen 数据路径及实际打包收集行为。
- [x] 加入 PyInstaller 数据清单和复制目录，Docker 保留资源目录内容。
- [x] 补充示例、认证、编码、发布范围和 Docker Git 构建规则。
- [x] 运行相关回归测试与 `git diff --check`，检查改动范围。

## 验证结果

- 资源、tools、batch、OAuth、output schema、请求大小限制等相关回归：287 passed。
- MCP SDK 通过真实本地 HTTP 完成 initialize/list/read/templates。
- 最小 PyInstaller 程序打包成功，从 `/` 启动可读取包内资源；发行复制及 macOS bundle 复制测试通过。
- 审查补充并验证：打包前拒绝目录内及根目录自身的符号链接，POSIX 特殊文件名可往返读取。
- `bash -n build/script/docker_build_bg.sh` 与 `git diff --check` 通过。
- Docker 已验证：复用现有 `petp-background:amd64-local` 依赖层，以当前 Dockerfile 的应用层及 `.dockerignore` 构建临时 `linux/amd64` 镜像；4 个资源（README、中文 Markdown、隐藏 JSON、二进制文件）均成功打包并按字节读取。容器内实际 BackgroundHttpServer 路由的 JSON/SSE initialize/list/read/templates、401 认证和目录越界检查通过；测试将无关的 processor 预热设为空操作。临时容器、镜像及测试文件已清理。
- 未运行完整 PETP 跨平台发行构建或重新构建 Docker 系统/Python 依赖层。没有发布或自动提交。
