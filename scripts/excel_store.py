import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from fastembed import SparseTextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, SparseVector, SparseVectorParams, VectorParams
from sentence_transformers import SentenceTransformer

from app.core.logger import get_logger

logger = get_logger(__name__)
QDRANT_URL = "http://localhost:6333"
QDRANT_API_KEY = "<SECRET>"
QDRANT_URL_CLOUD = "https://9575cb5c-e7d2-4a81-bd34-24cb01b47115.us-west-1-0.aws.cloud.qdrant.io:6333"
EMBEDDER_MODEL = "BAAI/bge-large-en"
SPARSE_MODEL = "Qdrant/bm25"
FILE_PATH = "media/csv/ck.csv"
COLLECTION_NAME = "BIIA_cricket_match"


class ExcelParser:
    file_type = "excel"

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_type = "csv" if self.file_path.endswith("csv") else "excel"
        print("EXCEL File is calling.....................e")

    def classify_columns(self, df):
        text_cols = []
        numeric_cols = []

        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                numeric_cols.append(col)
            else:
                text_cols.append(col)

        return text_cols, numeric_cols

    def _normalize_metadata_value(self, value: Any) -> Any:
        if pd.isna(value):
            return None

        if hasattr(value, "item"):
            try:
                value = value.item()
            except (ValueError, TypeError):
                pass

        if isinstance(value, (str, int, float, bool)):
            return value

        return str(value)

    def build_metadata(self, row, text_cols, numeric_cols):
        metadata = {}

        for col in text_cols[:3]:
            val = row[col]
            if pd.notna(val):
                metadata[col.lower()] = self._normalize_metadata_value(val)

        for col in numeric_cols[:5]:
            val = row[col]
            if pd.notna(val):
                metadata[col.lower()] = self._normalize_metadata_value(val)

        return metadata

    def _read_all_sheets(self) -> dict:
        path = Path(self.file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        if self.file_path.endswith(".csv"):
            return {"default": pd.read_csv(self.file_path)}

        return pd.read_excel(self.file_path, sheet_name=None)

    def split_excel(self) -> list[dict[str, Any]]:
        sheets = self._read_all_sheets()
        docs = []

        for sheet_name, df in sheets.items():
            df = df.dropna(how="all").fillna("")

            columns = list(df.columns)[:20]
            text_cols, numeric_cols = self.classify_columns(df)

            for row_index, row in enumerate(df.to_dict(orient="records"), start=1):
                text = ", ".join(
                    f"{col}: {row[col]}"
                    for col in columns
                    if str(row[col]).strip() != ""
                )
                metadata = self.build_metadata(row, text_cols, numeric_cols)
                metadata["sheet_name"] = sheet_name
                metadata["row_number"] = row_index

                if text:
                    docs.append(
                        {
                            "text": f"[Sheet: {sheet_name}] {text}",
                            "metadata": metadata,
                        }
                    )

        return docs

    def to_chunks(self) -> list[dict[str, Any]]:
        return self.split_excel()


if __name__ == "__main__":
    excel1 = ExcelParser(file_path=FILE_PATH)
    print(excel1.to_chunks())


class Embedder:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDER_MODEL)
        self.sparse_model = SparseTextEmbedding(model_name=SPARSE_MODEL)

    def encoder(self, chunk_list: list[str]) -> list:
        vectors = self.model.encode(chunk_list, normalize_embeddings=True)
        return vectors

    def get_sparse_embeddings(self, texts: list[str]) -> list[SparseVector]:
        embeddings = list(self.sparse_model.embed(texts))
        return [
            SparseVector(
                indices=e.indices.tolist(),
                values=e.values.tolist()
            )
            for e in embeddings
        ]


if __name__ == "__main__":
    data = [
        "Artificial intelligence is the simulation of human intelligence.",
        "Machine learning is a subset of AI.",
    ]
    embedder = Embedder()
    embedder.encoder(chunk_list=data)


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

        BATCH_SIZE = 32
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
