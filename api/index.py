"""
api/index.py - Vercel serverless entry point.
"""

from mangum import Mangum
from app.main import app

# lifespan="auto" lets Mangum handle startup/shutdown events
handler = Mangum(app, lifespan="auto")
