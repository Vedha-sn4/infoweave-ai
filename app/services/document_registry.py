import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.services.vector_store import (
    delete_document_chunks,
    list_indexed_documents,
)


logger = logging.getLogger(__name__)


def sync_legacy_document_metadata(session: Session) -> None:
    """Register existing Qdrant documents without changing their vectors."""
    indexed_documents = list_indexed_documents()
    existing_documents = {
        document.id: document
        for document in session.scalars(select(Document)).all()
    }

    for document_id, indexed in indexed_documents.items():
        existing = existing_documents.get(document_id)
        if existing:
            if existing.processing_status == "processing":
                if indexed["chunk_count"] == existing.chunk_count:
                    existing.processing_status = "indexed"
                else:
                    delete_document_chunks(document_id)
                    existing.processing_status = "failed"
                    existing.chunk_count = 0
            elif existing.processing_status == "failed":
                try:
                    delete_document_chunks(document_id)
                except Exception:
                    logger.exception(
                        "Could not clean up failed document vectors: %s",
                        document_id,
                    )
            elif existing.processing_status == "deleting":
                try:
                    delete_document_chunks(document_id)
                    session.delete(existing)
                except Exception:
                    logger.exception(
                        "Could not resume document deletion: %s",
                        document_id,
                    )
            continue

        filename = indexed["filename"]
        session.add(
            Document(
                id=document_id,
                filename=filename,
                file_type=Path(filename).suffix.lstrip(".").lower(),
                file_size=0,
                uploaded_at=None,
                processing_status="indexed",
                content_hash=None,
                chunk_count=indexed["chunk_count"],
            )
        )

    for document_id, document in existing_documents.items():
        if document_id in indexed_documents:
            continue
        if document.processing_status == "processing":
            document.processing_status = "failed"
        elif document.processing_status == "deleting":
            session.delete(document)
        elif document.processing_status == "indexed":
            document.processing_status = "failed"

    session.commit()
