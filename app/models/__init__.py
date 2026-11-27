from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="InfoWeave AI",
    description="Personal Information Intelligence Platform",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "Welcome to InfoWeave AI",
        "status": "running"
    }

@app.get("/api/v1/health")
def health_check():
    return {
        "application": "InfoWeave AI",
        "backend": "healthy",
        "version": "0.1.0"
    }

from app.models.document import Document

__all__ = ["Document"]
