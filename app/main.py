"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database.connection import init_db, close_db
from app.routers import jobs, chat, admin, favorites


STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="直播招聘小助手",
    description="AI 驱动的直播行业招聘信息筛选助手",
    version="1.0.0",
    lifespan=lifespan,
)

# ── API Routers (must be included before static mount) ──
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")
app.include_router(admin.router)
app.include_router(favorites.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ── SPA catch-all: serve index.html for non-API routes ──
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


@app.exception_handler(StarletteHTTPException)
async def not_found_handler(request, exc):
    """For non-API 404s, serve index.html (SPA client-side routing)."""
    if exc.status_code == 404 and not request.url.path.startswith("/api/"):
        index = STATIC_DIR / "index.html"
        if index.exists():
            from fastapi.responses import HTMLResponse
            return HTMLResponse(index.read_text(encoding="utf-8"), status_code=200)
    raise exc
