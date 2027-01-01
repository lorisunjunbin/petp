# AGENTS.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## 5, What is this project: 

A lightweight Flask web app that introduces PETP from a marketing/documentation perspective. It has public landing pages, a session-protected file viewer, and a Basic Auth API for file search.

## Running

```bash
pip install -r requirements.txt
python app.py        # http://localhost:5555
```

Default credentials: `petp` / `petp`, `petp-admin` / `petp-admin`

Language switch: append `?lang=en` or `?lang=zh` to any page URL.

## Docker

```bash
# Standard build (from webapp/)
docker build -t petp-webapp:latest .
docker run --rm -p 5555:5555 \
  -e WEBAPP_USERS='petp:petp,petp-admin:petp-admin' \
  -e WEBAPP_SECRET_KEY='change-me-in-production' \
  petp-webapp:latest

# NAS / linux/amd64 cross-build (from Apple Silicon)
docker --context=desktop-linux buildx build \
  --builder desktop-linux \
  --platform linux/amd64 \
  -t petp-webapp:amd64 --load .
docker save -o petp-webapp_amd64.tar petp-webapp:amd64
```

## Image assets & syncing

The webapp must be self-contained (no dependency on `../image/` at runtime in Docker).

**Image serving priority** (`app.py` route `/petp-image/<path>`):
1. `static/images/` — final location (populated by Docker build or manual copy)
2. `build_assets/` — staging directory checked into git; used as fallback in local dev
3. `../image/` — parent repo fallback (only works in local dev, not Docker)

**`scripts/prepare_assets.py`** — generic copy utility used in two contexts:

```bash
# 1. Sync from project /image → build_assets (after upstream images change)
python scripts/prepare_assets.py \
    --source ../image \
    --target build_assets \
    --files PETP_overview.png PETP_overview_windows.png \
            HTTP_SERVICE_ENABLED.png petp_as_standard_mcp_server.png \
            claude-code-mcp-tool.png DEEPSEEK-MCP.png user_manual.png

# 2. Docker build (Dockerfile runs this automatically)
#    build_assets → static/images
```

**When to sync:** After any image is added/updated in the project `image/` directory that the webapp references. Check templates for `/petp-image/` paths to see which files are needed.

## Configuration (env vars)

| Variable | Default | Description |
|---|---|---|
| `PORT` | `5555` | Listening port |
| `SHARED_FOLDER` | `shared` | Folder exposed via file viewer |
| `WEBAPP_USERS` | `petp:petp,petp-admin:petp-admin` | Comma-separated `user:pass` pairs |
| `WEBAPP_SECRET_KEY` | random | Flask session secret (set in production) |

## Architecture

**`app.py`** — single Flask app file with all routes. No blueprints.

**Auth — two separate mechanisms:**
- Session-based login (`/login` POST sets `session['logged_in']`) protects page routes (`/fileviewer`) and the file download endpoint (`POST /<SHARED_FOLDER>/<path>`).
- HTTP Basic Auth (via `flask-httpauth`) protects the JSON API (`GET /api/v1/search/files/`).

**`config.py`** — reads env vars at import time: `PORT`, `SHARED_FOLDER`, `WEBAPP_USERS` (parsed into a werkzeug password-hash dict).

**`translations.py`** — self-contained i18n. All UI strings live in the `TRANSLATIONS` dict keyed by logical name → `{"en": ..., "zh": ...}`. `get_locale()` resolves locale from: `?lang=` query param (persisted to session) → `session['lang']` → `Accept-Language` header → `"en"`. `make_translator(locale)` returns a `t(key)` function injected into every template via `@app.context_processor`.

**Templates** use Jinja2 with `{{ t('key') }}` for all visible text. Language switch links are injected as `url_lang_en` / `url_lang_zh` context variables.

**`static/js/common.js`** — file viewer logic. On each keyup in the search input it calls `GET /api/v1/search/files/?q=<term>` (jQuery AJAX). Results are rendered as `<form method="POST">` elements so that file downloads go through the session-protected POST endpoint.

**`scripts/prepare_assets.py`** — CLI script run during Docker build to copy images from `build_assets/` into `static/images/`. The image serving route (`/petp-image/<path>`) prefers `static/images/` first, then falls back to the parent repo's `image/` folder.

## Design system

CSS lives in `static/css/genesis.css`. Design tokens and component guidelines are documented in `genesis-DESIGN.md`. Key colors: indigo `#6366F1` (primary/interactive), near-black `#0A0A0A` (text), `#FAFAFA` (background). Typography: General Sans (headings), DM Sans (body), JetBrains Mono (code) — loaded from Fontshare/Google Fonts. Follow the 4px spacing grid.

## Adding a new page

1. Add a route in `app.py` with `render_template('yourpage.html')`.
2. Add all visible strings to `TRANSLATIONS` in `translations.py` (both `en` and `zh`).
3. Create `templates/yourpage.html` using `{{ t('key') }}` for all text.
4. Add a `title_yourpage` translation key and set `<title>{{ t('title_yourpage') }}</title>`.

## Updating the About/Changelog page

> This is the webapp half of the repo-wide **Content-Change Workflow** (root `AGENTS.md` §5.1): every user-facing change updates `CHANGELOG.md` + `readme.md`/`readme_cn.md` + `docs/` **and** the two webapp steps below.

1. Add translation key(s) in `translations.py` with `"en"` and `"zh"` values (key pattern: `cl_YYYY_MM_description`).
2. Add a `<tr>` row in `templates/about.html` referencing `{{ t('cl_...') }}` — newest entries at top.

## CSS

- `genesis.css` — design system (tokens, components, layout). Primary stylesheet.
- `style.css` — legacy/override styles. Prefer adding to `genesis.css` for new work.
