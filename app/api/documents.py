
import logging

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.schemas.nlp import NLPRequest
from app.services.nlp_processor import analyze_text
from app.services.document_processor import extract_text
from app.services.huggingface_processor import analyze_with_huggingface
from app.services.vector_store import delete_document_chunks


router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"]
)
logger = logging.getLogger(__name__)


def serialize_document(document: Document) -> dict:
    return {
        "id": document.id,
        "filename": document.filename,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "uploaded_at": (
            document.uploaded_at.isoformat()
            if document.uploaded_at
            else None
        ),
        "processing_status": document.processing_status,
        "chunk_count": document.chunk_count,
    }


@router.get("")
def list_documents(
    search: str = Query(default="", max_length=255),
    db: Session = Depends(get_db),
):
    statement = select(Document)
    if search.strip():
        statement = statement.where(
            Document.filename.ilike(f"%{search.strip()}%")
        )
    documents = db.scalars(
        statement.order_by(Document.uploaded_at.desc().nullslast())
    ).all()
    return {
        "documents": [serialize_document(document) for document in documents],
        "total": len(documents),
        "document_count": db.scalar(select(func.count()).select_from(Document)),
    }


@router.get("/search")
def search_documents(
    filename: str = Query(min_length=1, max_length=255),
    db: Session = Depends(get_db),
):
    documents = db.scalars(
        select(Document)
        .where(Document.filename.ilike(f"%{filename.strip()}%"))
        .order_by(Document.uploaded_at.desc().nullslast())
    ).all()
    return {
        "documents": [serialize_document(document) for document in documents],
        "total": len(documents),
    }


@router.get("/{document_id}")
def get_document(document_id: str, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    return serialize_document(document)


@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    if document.processing_status == "processing":
        raise HTTPException(
            status_code=409,
            detail="Document is still being processed.",
        )

    document.processing_status = "deleting"
    db.commit()

    try:
        delete_document_chunks(document_id)
    except Exception as error:
        logger.exception("Could not delete vectors for document %s", document_id)
        raise HTTPException(
            status_code=503,
            detail="Document deletion is pending. Retry the delete request.",
        ) from error

    db.delete(document)
    try:
        db.commit()
    except Exception as error:
        db.rollback()
        logger.exception("Could not remove metadata for document %s", document_id)
        raise HTTPException(
            status_code=500,
            detail="Document vectors were deleted, but metadata cleanup failed. Retry the delete request.",
        ) from error
    return {"success": True, "document_id": document_id}


# --------------------------------------------------
# 1. Upload and extract document text
# --------------------------------------------------

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided."
        )

    try:
        file_content = await file.read()

        extracted_text = extract_text(
            file.filename,
            file_content
        )

        return {
            "success": True,
            "filename": file.filename,
            "file_type": file.filename.split(".")[-1].lower(),
            "characters_extracted": len(extracted_text),
            "preview": extracted_text[:500],
            "extracted_text": extracted_text
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("Document extraction failed")
        raise HTTPException(
            status_code=500,
            detail="Document extraction failed. Check backend logs."
        )

    finally:
        await file.close()


# --------------------------------------------------
# 2. Analyze text using NLP
# --------------------------------------------------

@router.post("/analyze")
async def analyze_document(request: NLPRequest):

    try:
        return analyze_text(request.text)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("NLP processing failed")
        raise HTTPException(
            status_code=500,
            detail="NLP processing failed. Check backend logs."
        )


# --------------------------------------------------
# 3. Extract and analyze document together
# --------------------------------------------------

@router.post("/process")
async def process_document(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename provided."
        )

    try:
        file_content = await file.read()

        extracted_text = extract_text(
            file.filename,
            file_content
        )

        nlp_result = analyze_text(extracted_text)

        return {
            "success": True,
            "filename": file.filename,
            "file_type": file.filename.split(".")[-1].lower(),
            "characters_extracted": len(extracted_text),
            "extracted_text": extracted_text,
            "nlp_analysis": nlp_result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("Document processing failed")
        raise HTTPException(
            status_code=500,
            detail="Document processing failed. Check backend logs."
        )

    finally:
        await file.close()


# --------------------------------------------------
# 4. Analyze text using Hugging Face
# --------------------------------------------------

@router.post("/analyze/huggingface")
async def analyze_huggingface(request: NLPRequest):

    try:
        return analyze_with_huggingface(request.text)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        logger.exception("Hugging Face analysis unavailable")
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        logger.exception("Hugging Face analysis failed")
        raise HTTPException(
            status_code=500,
            detail="Hugging Face analysis failed. Check backend logs."
        )
