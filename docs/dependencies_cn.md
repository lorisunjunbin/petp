# 依赖管理

PETP 使用模块化依赖结构 — 按处理器类别拆分，便于灵活安装和最小化打包。

推荐使用 Python 3.15.3。本地 `OCR` 和 `CAPTCHA` 处理器已移除；
请通过 GUI 将使用它们的 Execution 迁移至支持图像输入的大模型。

---

## 使用 `uv` 安装（推荐）

[`uv`](https://docs.astral.sh/uv/) 是高速 Python 包管理器（比 pip 快 10-100 倍），兼容现有 requirements 文件。

```bash
pip install -U uv

# 方式 A（推荐）：创建并使用虚拟环境
uv venv --python 3.15.3
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -r requirements.lock

# 方式 B：显式安装到系统 Python
uv pip install --system -r requirements.lock
```

## 安装配置

```bash
# 完整安装（GUI 桌面）
uv pip install -r requirements.lock

# 后台服务（无 GUI）
uv pip install -r requirements-nogui.lock

# Docker（无头，无浏览器自动化）
uv pip install -r requirements-docker.lock

# 自定义组合
uv pip install -r requirements/core.txt -r requirements/ssh-sftp.txt -r requirements/http-client.txt
```

---

## 依赖分组

| 文件 | 分类 | 包 |
|------|------|-----|
| `core.txt` | 核心框架 | pyyaml, cryptocode, croniter, cron-descriptor, python-dateutil |
| `http-client.txt` | HTTP 请求 | requests, httpx, httpx-sse |
| `web-automation.txt` | 浏览器自动化 | selenium, urllib3, Pillow |
| `web-scraping.txt` | 网页抓取 | beautifulsoup4, lxml |
| `data-processing.txt` | JSON 处理 | jsonpath-python |
| `excel-data.txt` | Excel 与数据 | openpyxl, pandas |
| `chart.txt` | 可视化 | matplotlib |
| `document.txt` | 文档处理 | python-docx |
| `ssh-sftp.txt` | SSH / SFTP | paramiko |
| `gui-automation.txt` | 桌面自动化 | pyautogui, pyperclip |
| `gui-wxpython.txt` | 桌面 GUI | wxpython |
| `database.txt` | 数据库 | psycopg, mysql-connector-python, hdbcli（按需启用） |
| `ai-gemini.txt` | Google Gemini AI | google-genai |
| `ai-deepseek.txt` | DeepSeek AI | openai |
| `ai-ollama.txt` | Ollama 本地 LLM | ollama |
| `ai-zhipu.txt` | 智谱 Z.AI | zai-sdk |
| `ai-anthropic.txt` | Anthropic / Zhipu / Hyperspace | anthropic |
| `mcp.txt` | MCP 协议 | mcp |
| `javascript.txt` | JS 引擎 | pythonmonkey |
| `video-download.txt` | 视频下载 | pytubefix |
| `http-service.txt` | HTTP 服务器 | fastapi, uvicorn |
| `webapp.txt` | Web 应用 | Flask, flask-httpauth, werkzeug, gunicorn |
| `system-build.txt` | 系统工具 | psutil, pyinstaller |

---

## 锁定版本（`uv pip compile`）

分组 `.txt` 固定直接依赖；随项目维护的 `.lock` 固定完整依赖树，面向 Python 3.15.3 并保留跨平台标记。Docker 使用锁文件安装。升级时先更新分组版本，再生成所有受影响的锁文件，并在虚拟环境中验证：
`--upgrade` 同时刷新间接依赖，但不会覆盖直接依赖的固定版本。

```bash
# 编译单个分组
uv pip compile requirements/core.txt --upgrade --python-version 3.15.3 --universal -o requirements/core.lock

# 编译全部
uv pip compile requirements.txt --upgrade --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o requirements.lock
uv pip compile requirements-nogui.txt --upgrade --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o requirements-nogui.lock
uv pip compile requirements-docker.txt --upgrade --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o requirements-docker.lock
uv pip compile portable/requirements.txt --upgrade --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o portable/requirements.lock
uv pip compile webapp/requirements.txt --upgrade --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o webapp/requirements.lock
```

---

## 2027 年 1 月依赖更新

已按 Python 3.15.3 重新生成五套锁文件，本次更新的直接依赖：

- AI 客户端：`openai` 3.77.0、`anthropic` 2.25.0、`google-genai` 3.12.0。
- GUI 与核心：`wxpython` 4.4.0、`pyyaml` 6.0.5、`croniter` 8.0.1、`cron-descriptor` 2.3.29。
- MCP、HTTP 与下载：`mcp` 2.4.1、`httpx2` 2.18.4、`fastapi` 0.170.9、`uvicorn` 0.58.0、`urllib3` 2.8.1、`pytubefix` 11.5.0。

Portable 同步更新 PyYAML、croniter 与 urllib3。Webapp 的依赖版本保持不变。

## 更新依赖

```bash
# 使用 uv
uv pip install -r requirements.lock

# 使用 pip
pip install -r requirements.lock
```
