"""
FastAPI entry point for the Universal Loan Intelligence Engine.
Mounts all routers and exposes the /health endpoint.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from routers import upload, pipeline, chat

app = FastAPI(
    title="Universal Loan Intelligence Engine",
    description="Automated multi-document loan risk assessment platform",
    version="1.0.0",
)

# CORS — allow the Vite dev server and any configured frontend origin
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api/upload", tags=["upload"])
app.include_router(pipeline.router, prefix="/api/pipeline", tags=["pipeline"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])


@app.get("/health", tags=["health"])
def health_check():
    """Returns service health status."""
    return {"status": "ok"}
