
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Load model once and reuse it
embedding_model = SentenceTransformer(MODEL_NAME)

def generate_embeddings(texts: list) -> list:
    """Convert text chunks into numerical embeddings."""

    if not texts:
        raise ValueError("Text list cannot be empty.")

    if not all(isinstance(text, str) and text.strip() for text in texts):
        raise ValueError("Every input must be a non-empty string.")

    embeddings = embedding_model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False
    )

    return embeddings.tolist()

def get_embedding_dimension() -> int:
    """Return the embedding vector dimension."""

    return embedding_model.get_sentence_embedding_dimension()

def embed_text(text: str) -> list:
    """Generate an embedding for a single text."""

    if not text or not text.strip():
        raise ValueError("Text cannot be empty.")

    return generate_embeddings([text])[0]