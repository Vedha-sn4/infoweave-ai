
import re


def split_into_sentences(text: str) -> list:
    """Split text into manageable sentences."""

    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", text)
        if sentence.strip()
    ]


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150
) -> list:
    """
    Split document text into overlapping chunks.

    chunk_size and overlap are measured in characters.
    """

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    sentences = split_into_sentences(text)

    chunks = []
    current_chunk = ""

    for sentence in sentences:

        # Handle sentences larger than the chunk size
        if len(sentence) > chunk_size:
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            start = 0

            while start < len(sentence):
                end = start + chunk_size
                piece = sentence[start:end].strip()

                if piece:
                    chunks.append(piece)

                start += chunk_size - overlap

            continue

        candidate = (
            f"{current_chunk} {sentence}".strip()
            if current_chunk
            else sentence
        )

        if len(candidate) <= chunk_size:
            current_chunk = candidate

        else:
            if current_chunk:
                chunks.append(current_chunk.strip())

            # Preserve context from the previous chunk
            overlap_text = (
                current_chunk[-overlap:]
                if overlap > 0
                else ""
            )

            current_chunk = f"{overlap_text} {sentence}".strip()

            if len(current_chunk) > chunk_size:
                current_chunk = current_chunk[-chunk_size:]

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return [
        {
            "chunk_id": index,
            "text": chunk,
            "character_count": len(chunk)
        }
        for index, chunk in enumerate(chunks)
    ]
