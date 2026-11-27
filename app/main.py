
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.documents import router as documents_router
from app.api.knowledge import router as knowledge_router
from app.api.rag import router as rag_router
from app.core.config import settings
from app.database import SessionLocal, engine, initialize_database
from app.services.document_registry import sync_legacy_document_metadata


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    with SessionLocal() as session:
        sync_legacy_document_metadata(session)
    yield
    engine.dispose()

app = FastAPI(
    title=settings.app_name,
    description="Personal Information Intelligence Platform",
    version=settings.app_version,
    lifespan=lifespan,
)

app.include_router(knowledge_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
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
        "application": settings.app_name,
        "backend": "healthy",
        "version": settings.app_version
    }


app.include_router(documents_router)
app.include_router(rag_router)
