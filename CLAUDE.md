# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Start the server
bash start.sh                              # Full setup (venv, deps, Playwright, DB, server)
# Or directly (after first setup):
DYLD_LIBRARY_PATH="" .venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Trigger scraping from CLI
curl -X POST http://localhost:8000/api/v1/admin/scrape/start \
  -H 'Content-Type: application/json' \
  -d '{"platform":"zhaopin","keyword":"主播","max_pages":3}'

# Check server / API
curl http://localhost:8000/api/v1/jobs/stats
curl "http://localhost:8000/api/v1/jobs?city=广州&keyword=主播"
```

## Architecture

### Stack
- **Backend**: Python 3.13+ / FastAPI + aiosqlite (SQLite)
- **Frontend**: Pure HTML/CSS/JS, no build tools, no framework
- **Scraper**: Playwright (Chromium) for browser automation
- **AI**: Multi-provider LLM (Anthropic Claude or OpenAI-compatible: DeepSeek, Qwen, GLM)

### Project Layout
```
app/
  main.py                   # FastAPI entry, router registration, static file mount
  config.py                 # .env config loader (Settings class)
  database/
    connection.py           # aiosqlite singleton, init_db() with migrations
    schema.py               # CREATE TABLE statements
  routers/
    jobs.py                 # GET /jobs, /jobs/stats, /jobs/{id}
    chat.py                 # Conversation CRUD + SSE message streaming
    admin.py                # POST /admin/scrape/start, GET /scrape/status
    favorites.py            # Job favorites CRUD with heart rating
  services/
    job_service.py          # Job search/filter SQL queries
    search_service.py       # Bridges LLM tool params → job_service search
    chat_service.py         # AI chat loop (system prompt, tool use, multi-round)
    llm_client.py           # LLM adapter factory: AnthropicClient / OpenAIClient
  scraper/
    base.py                 # ScrapedJob dataclass, BaseScraper abstract class
    browser.py              # Playwright browser manager (stealth JS injection)
    rate_limiter.py         # Request frequency control
    parsers.py              # Salary/experience/education text parsers
    platform_zhaopin.py     # 智联招聘 scraper (extracts __INITIAL_STATE__ JSON)
    scheduler.py            # Scrape orchestrator, upserts to DB
  static/                   # Frontend SPA
    index.html              # Page structure + login overlay + comfort modal
    css/style.css           # All styles (pink/cute theme, responsive)
    js/
      app.js                # Init, login/auth, settings modal, comfort timer
      api.js                # All API calls (auto-adds X-Username header)
      chat.js               # ChatController: SSE stream, message rendering
      jobs.js               # JobResultsController: card creation, favorites, detail modal
```

### Key Data Flows

**Chat with AI**:
```
User input → API.sendMessage() → SSE POST /api/v1/chat/{id}/messages
  → chat_service.process_message()
    → Multi-round loop (max 5): LLM.create_message() → parse tool_calls → execute → feed back
    → LLM decides to respond → stream text tokens via SSE
  → Frontend parses "data: {"token":...}" lines → appends to bubble
  → "data: {"job_results":[...]}" → renders inline job cards
  → "data: {"done":true}" → refresh sidebar
```

**Auth** (purely frontend):
```
Login overlay → check USERS dict (master/zsy@666, admin/admin@888)
  → Store username in sessionStorage
  → All API calls include X-Username header
  → Backend filters conversations/favorites by X-Username
```

### Database Tables (SQLite)
- `companies` — company info (deduplicated by name)
- `jobs` — job listings (indexed on city/salary/experience/education)
- `chat_conversations` — per-user conversation sessions (username field for isolation)
- `chat_messages` — message history (user/assistant roles)
- `search_history` — structured search queries and result counts
- `scrape_runs` — scrape job tracking
- `favorites` — user job bookmarks with 1-5 heart rating

### Key Patterns
- **All DB operations use aiosqlite with async/await** — single connection singleton via `get_db()`
- **SSE streaming** for AI responses — frontend uses `ReadableStream` reader
- **Tool use** — AI decides when to call search_jobs / get_job_detail / get_stats
- **Normalized message format** — in-memory messages use `{role, content, tool_calls?, tool_call_id?}`, converted per LLM provider
- **Account isolation** — all chat/favorite endpoints check `X-Username` header, no server-side sessions
- **API Key priority**: request header X-Api-Key > LLM_API_KEY (.env) > ANTHROPIC_API_KEY (.env)

### Frontend Architecture Notes
- `ChatController` and `JobResultsController` are independent classes, connected via `window.app`
- Chat bubble has two child containers: `bubble-text` (innerHTML for text) and `bubble-cards` (appendChild for job card DOM elements) — prevents innerHTML from wiping cards
- Job cards include a heart/favorite toggle button, clicking opens a rating picker modal
- Comfort modal appears after 15 messages or 25 minutes of session
- Tooltips on sidebar buttons use `data-tooltip` attribute with CSS `::after` pseudo-element
