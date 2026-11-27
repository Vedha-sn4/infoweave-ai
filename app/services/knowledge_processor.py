
from app.services.chunking_processor import chunk_text
from app.services.embedding_processor import generate_embeddings

def prepare_document_for_search(text: str) -> dict:
    """
    Chunk a document and generate an embedding
    for every chunk.
    """

    if not text or not text.strip():
        raise ValueError("Document text cannot be empty.")

    chunks = chunk_text(
        text,
        chunk_size=1000,
        overlap=150
    )

    chunk_texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(chunk_texts)

    processed_chunks = []

    for chunk, embedding in zip(chunks, embeddings):
        processed_chunks.append({
            "chunk_id": chunk["chunk_id"],
            "text": chunk["text"],
            "character_count": chunk["character_count"],
            "embedding_dimension": len(embedding),
            "embedding": embedding
        })

    return {
        "success": True,
        "model": "sentence-transformers/all-MiniLM-L6-v2",
        "total_chunks": len(processed_chunks),
        "embedding_dimension": (
            len(embeddings[0]) if embeddings else 0
        ),
        "chunks": processed_chunks
    }