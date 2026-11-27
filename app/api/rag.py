
import logging

from fastapi import APIRouter, HTTPException

from app.schemas.rag import RAGRequest
from app.services.rag_processor import answer_document_question


router = APIRouter(
    prefix="/api/v1/rag",
    tags=["RAG Question Answering"]
)
logger = logging.getLogger(__name__)


@router.post("/ask")
async def ask_question(request: RAGRequest):
    try:
        result = await answer_document_question(
            question=request.question,
            top_k=request.top_k
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except Exception:
        logger.exception("Question answering failed")
        raise HTTPException(
            status_code=500,
            detail="Question answering failed. Check backend logs."
        )
