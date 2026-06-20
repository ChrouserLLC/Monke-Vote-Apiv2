"""
main.py - FastAPI application factory.

Monke Vote API v2
Made by Validation with love <3
AI assistance by ChatGPT
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.database import engine, Base
from app.routers import polls, admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# Create tables at import time — this works correctly with Mangum on Vercel
# because Mangum does NOT run the lifespan context by default.
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created/verified.")
except Exception as exc:
    logger.error("Failed to create database tables: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("App starting.")
    yield
    logger.info("App shutting down.")


app = FastAPI(
    title="Monke Vote API",
    description=(
        "Public voting/prediction API for Gorilla Tag fan games.\n\n"
        "**Made by Validation with love <3** | AI assistance by ChatGPT"
    ),
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(polls.router)
app.include_router(admin.router)


@app.get("/health", tags=["meta"], summary="Health check")
async def health():
    from sqlalchemy import text
    db_url = os.getenv("DATABASE_URL", "NOT SET")
    try:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        db_display = f"{parsed.scheme}://***@{parsed.hostname}{parsed.path}"
    except Exception:
        db_display = db_url[:20] + "..."

    db_ok = False
    db_error = None
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception as e:
        db_error = str(e)

    return {
        "status": "ok" if db_ok else "degraded",
        "service": "monke-vote-api",
        "version": "2.0.0",
        "credits": "Made by Validation with love <3 | AI assistance by ChatGPT",
        "database_url_set": os.getenv("DATABASE_URL") is not None,
        "database_url": db_display,
        "database_connected": db_ok,
        "database_error": db_error,
    }


# ---------------------------------------------------------------------------
# Root — fancy status page
# ---------------------------------------------------------------------------

STATUS_PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Monke Vote API</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Segoe UI', Arial, sans-serif;
      background: #1a1a2e;
      color: #eee;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      text-align: center;
      padding: 20px;
    }}
    .card {{
      background: #16213e;
      border-radius: 16px;
      padding: 40px 48px;
      max-width: 480px;
      width: 100%;
      box-shadow: 0 8px 32px rgba(0,0,0,0.4);
    }}
    .status-img {{
      width: 180px;
      height: 180px;
      border-radius: 50%;
      object-fit: cover;
      border: 4px solid #0f3460;
      margin-bottom: 24px;
    }}
    h1 {{ font-size: 1.8rem; margin-bottom: 8px; color: #e94560; }}
    .badge {{
      display: inline-block;
      padding: 6px 18px;
      border-radius: 999px;
      font-size: 1rem;
      font-weight: 700;
      margin: 12px 0 20px;
    }}
    .online  {{ background: #0f6b3d; color: #5cffa5; }}
    .offline {{ background: #6b0f0f; color: #ff9090; }}
    p {{ color: #aaa; font-size: 0.95rem; line-height: 1.6; }}
    .credits {{
      margin-top: 28px;
      font-size: 0.8rem;
      color: #555;
    }}
    .credits a {{ color: #e94560; text-decoration: none; }}
    .links {{ margin-top: 20px; }}
    .links a {{
      display: inline-block;
      margin: 4px 8px;
      color: #e94560;
      text-decoration: none;
      font-size: 0.9rem;
    }}
    .links a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="card" id="card">
    <img id="status-img" class="status-img" src="" alt="API Status" />
    <h1>Monke Vote API</h1>
    <span class="badge" id="badge">Checking...</span>
    <p id="status-text">Connecting to the API...</p>
    <div class="links">
      <a href="/docs">📄 Docs</a>
      <a href="/redoc">📚 ReDoc</a>
      <a href="/health">🩺 Health</a>
    </div>
    <div class="credits">
      Made by <strong>Validation</strong> with love &lt;3<br/>
      AI assistance by <a href="https://chat.openai.com" target="_blank">ChatGPT</a>
    </div>
  </div>

  <script>
    const ONLINE_IMG  = "https://i.pinimg.com/originals/7f/15/90/7f1590c6d75b225afdc584b708e69643.jpg";
    const OFFLINE_IMG = "https://i.pinimg.com/originals/29/2a/3c/292a3ce553dc4f8096f69a12fa55ae03.jpg";

    async function checkStatus() {{
      const badge = document.getElementById("badge");
      const img   = document.getElementById("status-img");
      const text  = document.getElementById("status-text");
      try {{
        const res  = await fetch("/health");
        const data = await res.json();
        const up   = data.database_connected === true;
        badge.textContent = up ? "🟢 API Online" : "🔴 API Degraded";
        badge.className   = "badge " + (up ? "online" : "offline");
        img.src           = up ? ONLINE_IMG : OFFLINE_IMG;
        text.textContent  = up
          ? "Everything is up and running. Use /docs to explore the API."
          : "The API is reachable but the database is having issues.";
      }} catch (e) {{
        badge.textContent = "🔴 API Offline";
        badge.className   = "badge offline";
        img.src           = OFFLINE_IMG;
        text.textContent  = "Cannot reach the API. It may be down or deploying.";
      }}
    }}

    checkStatus();
  </script>
</body>
</html>
"""


@app.get("/", tags=["meta"], response_class=HTMLResponse, include_in_schema=False)
async def root():
    return HTMLResponse(content=STATUS_PAGE_HTML)
