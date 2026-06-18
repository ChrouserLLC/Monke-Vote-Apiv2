"""
api/index.py - Vercel serverless entry point.

Vercel's Python runtime looks for a callable named `app` (or `handler`)
in api/index.py. We import our FastAPI app and wrap it with Mangum so it
speaks the AWS Lambda / Vercel function protocol.

Vercel routes all /api/* requests here via vercel.json rewrites,
but we expose the full app so /admin/* and /health also work.
"""

from mangum import Mangum
from app.main import app  # noqa: F401 — re-exported for direct import too

# Mangum adapts ASGI (FastAPI) to the AWS Lambda-compatible interface
# that Vercel's Python runtime uses.
handler = Mangum(app, lifespan="off")
