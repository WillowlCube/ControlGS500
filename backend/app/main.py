"""Entry point for the GS500 maintenance tracker API.

This module creates the FastAPI application, initializes the database on
startup and includes the routes defined in `routes.py`. It also
enables CORS to allow the JavaScript frontend served from a different
origin to communicate with the API.
"""

from __future__ import annotations

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import db
from .routes import router as api_router


def create_app() -> FastAPI:
    app = FastAPI(title="GS500 Maintenance API", version="0.1.0")
    # Initialize database
    db.init_db()
    # Include routes
    app.include_router(api_router, prefix="/api")
    # Set up CORS (allow all origins by default)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    return app


app = create_app()
