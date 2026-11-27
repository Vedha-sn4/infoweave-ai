import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DATABASE_URL", "sqlite://")

from app import main as main_module
from app.database import Base, get_db
from app.main import app
from app.models.document import Document
from app.services import vector_store


class DocumentManagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.session_factory = sessionmaker(
            bind=cls.engine,
            autoflush=False,
            expire_on_commit=False,
        )
        Base.metadata.create_all(bind=cls.engine)

    @classmethod
    def tearDownClass(cls):
        Base.metadata.drop_all(bind=cls.engine)
        cls.engine.dispose()

    def setUp(self):
        self.previous_qdrant_client = vector_store._client
        vector_store._client = QdrantClient(":memory:")
        vector_store.create_collection()

        def override_get_db():
            with self.session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        vector_store._client.close()
        vector_store._client = self.previous_qdrant_client
        with self.session_factory() as session:
            session.query(Document).delete()
            session.commit()

    def test_upload_search_delete_and_rag_retrieval(self):
        chunk = {
            "chunk_id": 0,
            "text": "InfoWeave test content",
            "character_count": 22,
            "embedding": [0.01] * vector_store.VECTOR_SIZE,
        }
        processed = {
            "chunks": [chunk],
            "total_chunks": 1,
            "embedding_dimension": vector_store.VECTOR_SIZE,
        }

        with (
            patch("app.api.knowledge.extract_text", return_value="test content"),
            patch(
                "app.api.knowledge.prepare_document_for_search",
                return_value=processed,
            ),
        ):
            response = self.client.post(
                "/api/v1/knowledge/index",
                files={"file": ("sample.txt", b"test content", "text/plain")},
            )
        self.assertEqual(response.status_code, 200, response.text)
        document_id = response.json()["document_id"]

        vector_store.store_chunks(
            "unrelated-document",
            "unrelated.txt",
            [dict(chunk, chunk_id=0)],
        )
        with self.session_factory() as session:
            session.add(
                Document(
                    id="unrelated-document",
                    filename="unrelated.txt",
                    file_type="txt",
                    file_size=20,
                    processing_status="indexed",
                    chunk_count=1,
                )
            )
            session.commit()

        listing = self.client.get(
            "/api/v1/documents",
            params={"search": "sample"},
        )
        self.assertEqual(listing.status_code, 200, listing.text)
        self.assertEqual(listing.json()["total"], 1)
        self.assertEqual(listing.json()["document_count"], 2)
        self.assertEqual(listing.json()["documents"][0]["id"], document_id)

        search = self.client.get(
            "/api/v1/documents/search",
            params={"filename": "sample"},
        )
        self.assertEqual(search.status_code, 200, search.text)
        self.assertEqual(search.json()["total"], 1)

        detail = self.client.get(f"/api/v1/documents/{document_id}")
        self.assertEqual(detail.status_code, 200, detail.text)
        self.assertEqual(detail.json()["processing_status"], "indexed")
        self.assertEqual(detail.json()["file_type"], "txt")
        self.assertEqual(detail.json()["file_size"], len(b"test content"))
        self.assertIsNotNone(detail.json()["uploaded_at"])

        with (
            patch("app.api.knowledge.extract_text", return_value="test content"),
            patch(
                "app.api.knowledge.prepare_document_for_search",
                return_value=processed,
            ),
        ):
            duplicate = self.client.post(
                "/api/v1/knowledge/index",
                files={"file": ("renamed.txt", b"test content", "text/plain")},
            )
        self.assertEqual(duplicate.status_code, 200, duplicate.text)
        self.assertTrue(duplicate.json()["already_indexed"])
        self.assertEqual(duplicate.json()["document_id"], document_id)

        before_delete = vector_store.search_similar_chunks(
            [0.01] * vector_store.VECTOR_SIZE
        )
        self.assertEqual(
            {match["document_id"] for match in before_delete},
            {document_id, "unrelated-document"},
        )

        deleted = self.client.delete(f"/api/v1/documents/{document_id}")
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(
            self.client.get("/api/v1/documents").json()["document_count"],
            1,
        )

        from app.services.rag_processor import answer_document_question

        with (
            patch(
                "app.services.rag_processor.embed_text",
                return_value=[0.01] * vector_store.VECTOR_SIZE,
            ),
            patch(
                "app.services.rag_processor.generate_answer",
                new_callable=AsyncMock,
                return_value="Test answer",
            ),
        ):
            rag_result = asyncio.run(
                answer_document_question("test question", top_k=5)
            )
        self.assertEqual(
            {match["document_id"] for match in rag_result["sources"]},
            {"unrelated-document"},
        )

    def test_failed_indexing_keeps_failure_record_and_cleans_vectors(self):
        processed = {
            "chunks": [],
            "total_chunks": 0,
            "embedding_dimension": vector_store.VECTOR_SIZE,
        }
        with (
            patch("app.api.knowledge.extract_text", return_value="failure case"),
            patch(
                "app.api.knowledge.prepare_document_for_search",
                return_value=processed,
            ),
            patch(
                "app.api.knowledge.store_chunks",
                side_effect=RuntimeError("simulated Qdrant failure"),
            ),
        ):
            response = self.client.post(
                "/api/v1/knowledge/index",
                files={"file": ("failure.txt", b"failure case", "text/plain")},
            )

        self.assertEqual(response.status_code, 500)
        with self.session_factory() as session:
            document = session.scalar(
                select(Document).where(Document.filename == "failure.txt")
            )
            self.assertIsNotNone(document)
            self.assertEqual(document.processing_status, "failed")
        self.assertEqual(
            vector_store.search_similar_chunks(
                [0.01] * vector_store.VECTOR_SIZE
            ),
            [],
        )

    def test_existing_qdrant_vectors_are_registered_without_reindexing(self):
        chunk = {
            "chunk_id": 0,
            "text": "Legacy content",
            "character_count": 14,
            "embedding": [0.01] * vector_store.VECTOR_SIZE,
        }
        vector_store.store_chunks("legacy-document", "legacy.pdf", [chunk])

        from app.services.document_registry import sync_legacy_document_metadata

        with self.session_factory() as session:
            sync_legacy_document_metadata(session)
            document = session.get(Document, "legacy-document")
            self.assertIsNotNone(document)
            self.assertEqual(document.processing_status, "indexed")
            self.assertEqual(document.chunk_count, 1)
            self.assertIsNone(document.uploaded_at)

    def test_metadata_survives_backend_lifespan_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "documents.sqlite"
            database_url = f"sqlite:///{database_path.as_posix()}"

            def run_backend(
                database_engine,
                database_session_factory,
                exercise,
            ):
                def override_database():
                    with database_session_factory() as session:
                        yield session

                def initialize_test_database():
                    Base.metadata.create_all(
                        bind=database_engine,
                        tables=[Document.__table__],
                    )

                app.dependency_overrides[get_db] = override_database
                with (
                    patch.object(main_module, "engine", database_engine),
                    patch.object(
                        main_module,
                        "SessionLocal",
                        database_session_factory,
                    ),
                    patch.object(
                        main_module,
                        "initialize_database",
                        initialize_test_database,
                    ),
                    patch.object(
                        main_module,
                        "sync_legacy_document_metadata",
                        lambda _session: None,
                    ),
                    TestClient(app) as client,
                ):
                    exercise(client, database_session_factory)

            first_engine = create_engine(database_url)
            first_session_factory = sessionmaker(
                bind=first_engine,
                expire_on_commit=False,
            )

            def create_document(_client, database_session_factory):
                with database_session_factory() as session:
                    session.add(
                        Document(
                            id="persistent-document",
                            filename="persistent.txt",
                            file_type="txt",
                            file_size=12,
                            processing_status="indexed",
                            content_hash="a" * 64,
                            chunk_count=1,
                        )
                    )
                    session.commit()

            run_backend(first_engine, first_session_factory, create_document)
            first_engine.dispose()

            restarted_engine = create_engine(database_url)
            restarted_session_factory = sessionmaker(
                bind=restarted_engine,
                expire_on_commit=False,
            )

            def verify_document(client, _session_factory):
                response = client.get(
                    "/api/v1/documents/persistent-document"
                )
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(
                    response.json()["filename"],
                    "persistent.txt",
                )

            run_backend(
                restarted_engine,
                restarted_session_factory,
                verify_document,
            )
            restarted_engine.dispose()


if __name__ == "__main__":
    unittest.main()
