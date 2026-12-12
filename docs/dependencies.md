# Dependencies

PETP uses a modular dependency structure — split by processor category for flexible installation and minimal packaging.

Python 3.15.3 is the recommended runtime. Local `OCR` and `CAPTCHA` processors
have been removed. Migrate executions using them through the GUI to a
vision-capable LLM.

---

## Install with `uv` (Recommended)

[`uv`](https://docs.astral.sh/uv/) is a fast Python package manager (10-100x faster than pip). Drop-in compatible with existing requirements files.

```bash
pip install -U uv

# Option A (recommended): create and use a virtual environment
uv venv --python 3.15.3
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -r requirements.lock

# Option B: install into system Python explicitly
uv pip install --system -r requirements.lock
```

## Install Profiles

```bash
# Full (GUI desktop)
uv pip install -r requirements.lock

# Background service (no GUI)
uv pip install -r requirements-nogui.lock

# Docker (headless, no browser automation)
uv pip install -r requirements-docker.lock

# Custom combination
uv pip install -r requirements/core.txt -r requirements/ssh-sftp.txt -r requirements/http-client.txt
```

---

## Dependency Groups

| File | Category | Packages |
|------|----------|----------|
| `core.txt` | Core framework | pyyaml, cryptocode, croniter, cron-descriptor, python-dateutil |
| `http-client.txt` | HTTP requests | requests, httpx, httpx-sse |
| `web-automation.txt` | Browser automation | selenium, urllib3, Pillow |
| `web-scraping.txt` | Web scraping | beautifulsoup4, lxml |
| `data-processing.txt` | JSON processing | jsonpath-python |
| `excel-data.txt` | Excel & data | openpyxl, pandas |
| `chart.txt` | Visualization | matplotlib |
| `document.txt` | Document processing | python-docx |
| `ssh-sftp.txt` | SSH / SFTP | paramiko |
| `gui-automation.txt` | Desktop automation | pyautogui, pyperclip |
| `gui-wxpython.txt` | Desktop GUI | wxpython |
| `database.txt` | Database | psycopg, mysql-connector-python, hdbcli (enable as needed) |
| `ai-gemini.txt` | Google Gemini AI | google-genai |
| `ai-deepseek.txt` | DeepSeek AI | openai |
| `ai-ollama.txt` | Ollama local LLM | ollama |
| `ai-zhipu.txt` | Zhipu Z.AI | zai-sdk |
| `ai-anthropic.txt` | Anthropic / Zhipu / Hyperspace | anthropic |
| `mcp.txt` | MCP Protocol | mcp |
| `javascript.txt` | JS engine | pythonmonkey |
| `video-download.txt` | Video download | pytubefix |
| `http-service.txt` | HTTP server | fastapi, uvicorn |
| `webapp.txt` | Web application | Flask, flask-httpauth, werkzeug, gunicorn |
| `system-build.txt` | System tools | psutil, pyinstaller |

---

## Lock Versions with `uv pip compile`

Group `.txt` files pin direct dependencies; committed `.lock` files pin the full dependency tree for Python 3.15.3 with platform markers. Docker installs from locks. Update group pins, regenerate affected locks, and test in a virtual environment:

```bash
# Compile a specific group
uv pip compile requirements/core.txt --python-version 3.15.3 --universal -o requirements/core.lock

# Compile the full set
uv pip compile requirements.txt --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o requirements.lock
uv pip compile requirements-nogui.txt --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o requirements-nogui.lock
uv pip compile requirements-docker.txt --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o requirements-docker.lock
uv pip compile portable/requirements.txt --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o portable/requirements.lock
uv pip compile webapp/requirements.txt --python-version 3.15.3 --universal --no-annotate --no-strip-extras -o webapp/requirements.lock
```

---

## Update Dependencies

```bash
# With uv
uv pip install -r requirements.lock

# With pip
pip install -r requirements.lock
```
