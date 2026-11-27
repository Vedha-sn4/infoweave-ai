
from app.services.embedding_processor import embed_text
from app.services.vector_store import search_similar_chunks
from app.services.llm_processor import generate_answer


async def answer_document_question(
    question: str,
    top_k: int = 5
) -> dict:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    # 1. Convert the question into an embedding
    query_embedding = embed_text(question)

    # 2. Retrieve relevant chunks from Qdrant
    matches = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=top_k
    )

    if not matches:
        return {
            "success": True,
            "question": question,
            "answer": (
                "I couldn't find relevant information "
                "in your uploaded documents."
            ),
            "sources": [],
            "retrieved_chunks": 0
        }

    # 3. Prepare document context
    context_parts = []

    for index, match in enumerate(matches, start=1):
        context_parts.append(
            f"""
SOURCE {index}
Filename: {match.get('filename', 'Unknown')}
Chunk ID: {match.get('chunk_id')}
Content:
{match.get('text', '')}
"""
        )

    context = "\n".join(context_parts)

    # 4. Generate an answer using Ollama
    answer = await generate_answer(
        question=question,
        context=context
    )

    # 5. Prepare source references
    sources = []

    for match in matches:
        sources.append({
            "filename": match.get("filename"),
            "document_id": match.get("document_id"),
            "chunk_id": match.get("chunk_id"),
            "similarity_score": match.get("similarity_score"),
            "relevant_text": match.get("text")
        })

    return {
        "success": True,
        "question": question,
        "answer": answer,
        "retrieved_chunks": len(matches),
        "sources": sources
    }
