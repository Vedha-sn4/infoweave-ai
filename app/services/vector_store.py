
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from qdrant_client import QdrantClient, models  # type: ignore[reportMissingImports]


VECTOR_SIZE = 384
COLLECTION_NAME = "infoweave_documents"

# Persistent local database directory
BASE_DIR = Path(__file__).resolve().parents[2]
QDRANT_PATH = BASE_DIR / "data" / "qdrant"

_client = None


def get_client():
    global _client

    if _client is None:
        QDRANT_PATH.mkdir(parents=True, exist_ok=True)
        _client = QdrantClient(path=str(QDRANT_PATH))

    return _client


def create_collection():
    client = get_client()

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE
            )
        )

    return {
        "success": True,
        "collection": COLLECTION_NAME
    }


def store_chunks(document_id: str, filename: str, chunks: list):
    client = get_client()
    create_collection()

    points = []

    for chunk in chunks:
        point_id = str(
            uuid5(
                NAMESPACE_URL,
                f"infoweave:{document_id}:{chunk['chunk_id']}"
            )
        )

        points.append(
            models.PointStruct(
                id=point_id,
                vector=chunk["embedding"],
                payload={
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_id": chunk["chunk_id"],
                    "text": chunk["text"],
                    "character_count": chunk["character_count"]
                }
            )
        )

    if points:
        client.upsert(
            collection_name=COLLECTION_NAME,
            points=points,
            wait=True
        )

    return {
        "success": True,
        "document_id": document_id,
        "stored_chunks": len(points)
    }


def delete_document_chunks(document_id: str) -> None:
    client = get_client()
    if not client.collection_exists(COLLECTION_NAME):
        return

    client.delete(
        collection_name=COLLECTION_NAME,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id),
                    )
                ]
            )
        ),
        wait=True,
    )


def list_indexed_documents() -> dict:
    client = get_client()
    if not client.collection_exists(COLLECTION_NAME):
        return {}

    documents = {}
    offset = None

    while True:
        points, offset = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=1000,
            offset=offset,
            with_payload=["document_id", "filename"],
            with_vectors=False,
        )
        for point in points:
            payload = point.payload or {}
            document_id = payload.get("document_id")
            filename = payload.get("filename")
            if not document_id or not filename:
                continue

            document = documents.setdefault(
                str(document_id),
                {"filename": str(filename), "chunk_count": 0},
            )
            document["chunk_count"] += 1

        if offset is None:
            break

    return documents


def search_similar_chunks(query_embedding: list, top_k: int = 5):
    client = get_client()
    create_collection()

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_embedding,
        limit=top_k,
        with_payload=True
    )

    matches = []

    for point in results.points:
        payload = point.payload or {}

        matches.append({
            "document_id": payload.get("document_id"),
            "filename": payload.get("filename"),
            "chunk_id": payload.get("chunk_id"),
            "text": payload.get("text"),
            "similarity_score": round(point.score, 4)
        })

    return matches


def get_collection_info():
    client = get_client()
    create_collection()

    info = client.get_collection(COLLECTION_NAME)

    return {
        "collection": COLLECTION_NAME,
        "vectors_count": info.points_count,
        "vector_dimension": VECTOR_SIZE,
        "status": str(info.status)
    }
