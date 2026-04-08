import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, SparseVectorParams, VectorParams

from app.core.config import COLLECTION_NAME, QDRANT_API_KEY, QDRANT_URL_CLOUD
from app.core.logger import get_logger
from app.models.embedder import Embedder

logger = get_logger(__name__)


class VectorStore:
    def __init__(self) -> None:
        logger.info("Initializing VectorStore and QdrantClient...")
        self.client = QdrantClient(
            url=QDRANT_URL_CLOUD, api_key=QDRANT_API_KEY, timeout=60
        )
        self.embedder = Embedder()
        self._ensure_collection_exists()

    def _ensure_collection_exists(self) -> None:
        if not self.client.collection_exists(collection_name=COLLECTION_NAME):
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config={
                    "dense": VectorParams(size=1024, distance=Distance.COSINE)
                },
                sparse_vectors_config={"sparse": SparseVectorParams()},
            )
            logger.info(f"Collection {COLLECTION_NAME} created.")

    def _prepare_chunk(self, chunk: Any) -> tuple[str, dict[str, Any]]:
        if isinstance(chunk, dict):
            text = str(chunk.get("text", "")).strip()
            metadata = chunk.get("metadata", {})
            if not isinstance(metadata, dict):
                metadata = {}
            return text, metadata

        return str(chunk).strip(), {}

    def save_in_vector_store(self, chunks: list, file_type: str, source_file: str) -> None:
        self._ensure_collection_exists()

        if not chunks:
            logger.warning(f"No chunks found for {source_file}. Skipping vector store save.")
            return

        prepared_chunks = []
        for chunk in chunks:
            text, metadata = self._prepare_chunk(chunk)
            if text:
                prepared_chunks.append({"text": text, "metadata": metadata})

        if not prepared_chunks:
            logger.warning(f"No non-empty chunks found for {source_file}. Skipping vector store save.")
            return

        BATCH_SIZE = 50
        for i in range(0, len(prepared_chunks), BATCH_SIZE):
            batch = prepared_chunks[i : i + BATCH_SIZE]
            batch_texts = [item["text"] for item in batch]
            dense_embeddings = self.embedder.encoder(chunk_list=batch_texts)
            sparse_embeddings = self.embedder.get_sparse_embeddings(texts=batch_texts)

            points = [
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector={
                        "dense": dense_embeddings[j].tolist(),
                        "sparse": sparse_embeddings[j],
                    },
                    payload={
                        "text": batch[j]["text"],
                        "file_type": file_type,
                        "source": source_file,
                        **batch[j]["metadata"],
                    },
                )
                for j in range(len(batch))
            ]

            self.client.upsert(collection_name=COLLECTION_NAME, points=points)
            logger.info(f"Stored chunks {i} to {i + len(batch)} (file_type: {file_type})")

        logger.info(f"Successfully saved {len(prepared_chunks)} chunks to Vector Store.")

    def close(self):
        self.client.close()


if __name__ == "__main__":
    vector_store = VectorStore()
    try:
        pass
    finally:
        vector_store.close()
