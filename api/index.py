"""
api/index.py - Vercel serverless entry point.

Monke Vote API v2
Made by Validation with love <3
AI assistance by ChatGPT
"""

from mangum import Mangum
from app.main import app

# lifespan="auto" lets Mangum handle startup/shutdown events
handler = Mangum(app, lifespan="auto")
