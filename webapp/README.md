## PETP WEB

This web project is designed to introduce PETP from three perspectives: technical architecture, core features, and applicable scenarios.

The introduction covers [V1.5.2](../docs/releases/V1.5.2.md): Python 3.15.3, dependency locks, MCP static resources, and migration from local OCR/CAPTCHA to vision-capable LLMs.

Lightweight Flask web app for PETP with:
- public landing pages (`/`, `/about`)
- session-based login for the file viewer (`/login` -> `/fileviewer`)
- Basic Auth API for file search (`/api/v1/search/files/`)

### Local Run

```bash
uv venv --python 3.15.3
source .venv/bin/activate  # Windows: .venv\Scripts\activate
uv pip install -r requirements.lock
python app.py
```

Open:
- Home: http://localhost:5555
- About: http://localhost:5555/about
- Login: http://localhost:5555/login
- File Viewer (after login): http://localhost:5555/fileviewer
- Default users: `petp` / `petp`, `petp-admin` / `petp-admin`

Tip:
- UI pages support language switch via `?lang=en` / `?lang=zh`.

### Route Overview

- `GET /` - home page
- `GET /about` - PETP intro page
- `GET|POST /login` - session login
- `GET /logout` - clear session and return home
- `GET /fileviewer` - session-protected file viewer
- `POST /<SHARED_FOLDER>/<path>` - session-protected file download endpoint used by the viewer
- `GET /api/v1/search/files/?q=<keyword>` - Basic Auth API for searching files
- `GET /petp-image/<path>` - project images (priority: `static/images/` → `build_assets/` → repository `image/`)

### Docker (Standalone Image)

- Base image: `python:3.15.3-slim`
- Build step runs `scripts/prepare_assets.py` to copy required images from `build_assets/` to `static/images/` (no external dependencies at runtime).

**Image assets managed in `build_assets/`:**

| File | Description |
|------|-------------|
| `PETP_overview.png` | macOS GUI overview |
| `PETP_overview_windows.png` | Windows GUI overview |
| `HTTP_SERVICE_ENABLED.png` | HTTP service screenshot |
| `petp_as_standard_mcp_server.png` | MCP server architecture |
| `claude-code-mcp-tool.png` | Claude Code integration |
| `DEEPSEEK-MCP.png` | DeepSeek MCP client |
| `user_manual.png` | First-run 4-step guide |

**Sync images from project `image/` directory** (run when upstream images change):

```bash
python scripts/prepare_assets.py \
    --source ../image \
    --target build_assets \
    --files PETP_overview.png PETP_overview_windows.png \
            HTTP_SERVICE_ENABLED.png petp_as_standard_mcp_server.png \
            claude-code-mcp-tool.png DEEPSEEK-MCP.png user_manual.png
```

Build from `webapp/` directory:

```bash
docker build -t petp-webapp:latest .
```

Run container:

```bash
docker run --rm -p 5555:5555 \
  -e PORT=5555 \
  -e SHARED_FOLDER=shared \
  -e WEBAPP_USERS='petp:petp,petp-admin:petp-admin' \
  -e WEBAPP_SECRET_KEY='change-me-in-production' \
  petp-webapp:latest
```

Run with host shared folder mounted:

```bash
docker run --rm -p 5555:5555 \
  -e PORT=5555 \
  -e SHARED_FOLDER=shared \
  -e WEBAPP_USERS='petp:petp' \
  -e WEBAPP_SECRET_KEY='change-me-in-production' \
  -v "$(pwd)/shared:/app/shared" \
  petp-webapp:latest
```

### Build for NAS (linux x64 / amd64)

On Apple Silicon or any non-x64 host, explicitly build `linux/amd64`; otherwise, the exported image may be rejected by NAS due to architecture mismatch.

1) Build an amd64 image from `webapp/`:

```bash
docker --context=desktop-linux buildx build \
  --builder desktop-linux \
  --platform linux/amd64 \
  -t petp-webapp:amd64 \
  --load \
  .
```

2) Verify image architecture (expected output includes `amd64/linux`):

```bash
docker image inspect petp-webapp:amd64 --format '{{.Architecture}}/{{.Os}}'
```

3) Export tar:

```bash
docker save -o petp-webapp_amd64.tar petp-webapp:amd64
```

4) Upload `petp-webapp_amd64.tar` to NAS, then import:

```bash
docker load -i petp-webapp_amd64.tar
```

5) Run on NAS (example):

```bash
docker run -d --name petp-webapp \
  -p 5555:5555 \
  -e PORT=5555 \
  -e SHARED_FOLDER=shared \
  -e WEBAPP_USERS='petp:petp,petp-admin:petp-admin' \
  -e WEBAPP_SECRET_KEY='change-me-in-production' \
  petp-webapp:amd64
```

6) Mount a NAS shared folder (example path):

```bash
docker run -d --name petp-webapp \
  -p 5555:5555 \
  -e PORT=5555 \
  -e SHARED_FOLDER=shared \
  -e WEBAPP_USERS='petp:petp' \
  -e WEBAPP_SECRET_KEY='change-me-in-production' \
  -v /volume1/docker/petp/shared:/app/shared \
  petp-webapp:amd64
```

### Config via Environment Variables

- `PORT` (default: `5555`)
- `SHARED_FOLDER` (default: `shared`)
- `WEBAPP_USERS` format: `user1:pass1,user2:pass2`
- `WEBAPP_SECRET_KEY` (optional but recommended in production)

### Notes

- Session login protects page routes (`/fileviewer` and shared-file endpoint).
- Basic Auth protects the search API (`/api/v1/search/files/`).
- If `WEBAPP_USERS` is not set, default users are generated from config defaults.
