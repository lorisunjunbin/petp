# PETP MCP Resources

此目录中的普通文件（含子目录）会随 PETP 打包，供已认证的 MCP 客户端读取。
例如 `docs/guide.md` 对应 `petp://resources/docs/guide.md`。本文件也是一个可读取的示例资源。

- `resources/list`：列出文件及其 URI、MIME 类型和字节数。
- `resources/read`：读取指定 URI；UTF-8 文本返回 `text`，二进制或其他编码返回 Base64 `blob`。
- `resources/templates/list`：返回空列表；静态文件没有参数化模板。

放入文件即表示允许所有已认证客户端读取，请只放打算发布的内容。
资源不会作为代码或 Execution 执行；没有订阅或变更通知。
发布目录应包含实际文件；打包前会拒绝符号链接，避免打包工具跟随链接公开目录外内容。
Docker 默认构建只收集 Git 跟踪/暂存的文件；新资源需要先纳入版本管理，或使用构建脚本的 `--dirty` 模式。
