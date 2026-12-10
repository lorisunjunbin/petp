# MCP 静态文件资源

用户希望 `mcp_resources/` 中的文件随 PETP 发布，并通过 MCP resources 读取。

## 方案

采用专用目录作为发布清单，递归暴露普通文件。相比单独维护 manifest，放入文件即可发布；相比复用 Execution 元数据，能提供任意文档和二进制文件。读取本身不执行任务。

- URI：`petp://resources/<相对路径>`，各路径段按 URI 规则编码。
- `resources/list` 返回稳定排序的完整目录（单页，不返回 `nextCursor`）；拒绝无效 cursor。
- `resources/read` 返回 UTF-8 文本 `text` 或 Base64 二进制 `blob`，带 MIME 类型。
- `resources/templates/list` 返回空数组：文件全部可枚举，没有参数化资源。
- 初始化声明 `resources`，不声明订阅或列表变更通知。
- 两种服务共用实现、认证和 JSON/SSE 响应；保留现有批量请求兼容行为。
- 校验 URI 与解码后的路径，拒绝目录穿越、跨目录符号链接和非普通文件；不返回服务器绝对路径。
- 开发/Docker 从项目目录读取；PyInstaller 从打包数据目录读取，不复制到 `~/.petp`。这是随版本发布的静态数据。
- 桌面和后台打包加入该目录；Docker 显式保留目录全部内容。默认 Docker 构建仍遵循现有 Git 文件选择规则。
- 打包前拒绝资源符号链接，避免 PyInstaller/复制工具解引用后扩大公开范围。

## 边界

目录内文件均向已认证 MCP 客户端公开。无新增配置、依赖、GUI、订阅、热更新推送或自动提交。不修改用户配置和 Execution YAML。

## 验证

测试真实临时文件、中文/特殊文件名、文本/二进制、空目录、非法 URI、路径穿越和符号链接；覆盖两种服务器、JSON/SSE、认证和批量请求。验证打包数据收集和 frozen 路径解析。
