"""
main_v1.py — Multi-modal PDF ingestion pipeline.

Extracts text, images, and tables from a PDF using PyMuPDF,
generates LLM descriptions via Gemini, and upserts dense + sparse
embeddings into a Qdrant collection.
"""

from __future__ import annotations

import time
import uuid
import functools
from pathlib import Path
from typing import Callable, TypeVar

import fitz
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from PIL import Image
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    SparseVectorParams,
    VectorParams,
)

from app.config import (
    FILE_PATH,
    GEMINI_API_KEY,
    QDRANT_API_KEY,
    QDRANT_URL_CLOUD,
)
from app.embedder import Embedder


CHUNK_SIZE: int = 500
CHUNK_OVERLAP: int = 50
IMAGE_MIN_PX: int = 80  # skip images smaller than this (pixels)
COLLECTION_NAME: str = "BIIA_cricket_images"
DENSE_VECTOR_SIZE: int = 1024
BATCH_SIZE: int = 32

RATE_LIMIT_MAX_RETRIES: int = 5
RATE_LIMIT_BASE_BACKOFF_S: float = 2.0  # seconds; doubles each retry

IMAGE_DESCRIBE_PROMPT: str = (
    "Explain this cricket chart clearly. "
    "Mention team comparison, key stats, and insights."
)
TABLE_SUMMARIZE_PROMPT: str = (
    "Explain this cricket table clearly and compare both teams:\n\n{markdown}"
)


genai.configure(api_key=GEMINI_API_KEY)
_gemini_model = genai.GenerativeModel("gemini-2.5-flash")

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    length_function=len,
    separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""],
)


class PDFExtractionError(Exception):
    """Raised when PDF extraction fails unexpectedly."""


class LLMRateLimitError(Exception):
    """Raised when the LLM rate limit is exhausted after all retries."""


class VectorStoreError(Exception):
    """Raised when a Qdrant operation fails."""


# Retry decorator for Gemini rate limits
F = TypeVar("F", bound=Callable)


def retry_on_rate_limit(
    max_retries: int = RATE_LIMIT_MAX_RETRIES,
    base_backoff: float = RATE_LIMIT_BASE_BACKOFF_S,
) -> Callable[[F], F]:
    """Exponential-backoff retry for Gemini ResourceExhausted (429) errors."""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            backoff = base_backoff
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except ResourceExhausted:
                    if attempt == max_retries:
                        raise LLMRateLimitError(
                            f"{func.__name__} hit rate limit after "
                            f"{max_retries} retries."
                        )
                    time.sleep(backoff)
                    backoff *= 2

        return wrapper  # type: ignore[return-value]

    return decorator


# LLM helpers

@retry_on_rate_limit()
def describe_image(img_path: str) -> str:
    """
    Call the Gemini vision model to describe a saved image.

    Args:
        img_path: Absolute or relative path to the image file.

    Returns:
        A natural-language description of the image content.
    """
    img = Image.open(img_path)
    response = _gemini_model.generate_content([img, IMAGE_DESCRIBE_PROMPT])
    return response.text


@retry_on_rate_limit()
def summarize_table(markdown: str) -> str:
    """
    Call the Gemini model to summarise a markdown table.

    Args:
        markdown: The table in GitHub-flavoured Markdown format.

    Returns:
        A natural-language summary of the table.
    """
    prompt = TABLE_SUMMARIZE_PROMPT.format(markdown=markdown)
    response = _gemini_model.generate_content(prompt)
    return response.text


# PDF extraction
def _table_to_markdown(rows: list[list]) -> str:
    """Convert a list-of-rows (from PyMuPDF) to GFM markdown."""
    header = "| " + " | ".join(str(c) for c in rows[0]) + " |"
    separator = "|" + "|".join(["---"] * len(rows[0])) + "|"
    body = "\n".join(
        "| " + " | ".join(str(c or "") for c in row) + " |"
        for row in rows[1:]
    )
    return "\n".join([header, separator, body])


def extract(pdf_path: str, output_dir: str = "output") -> list[Document]:
    """
    Extract text, images, and tables from a PDF.

    Each content type becomes one or more LangChain Documents:
    - text  → chunked with RecursiveCharacterTextSplitter
    - image → described by Gemini vision, stored as a single Document
    - table → summarised by Gemini, stored as a single Document

    Args:
        pdf_path:   Path to the source PDF file.
        output_dir: Directory where image files will be saved.

    Returns:
        A list of LangChain Documents ready for embedding.

    Raises:
        PDFExtractionError: If the file cannot be opened.
    """
    image_dir = Path(output_dir) / "images"
    image_dir.mkdir(parents=True, exist_ok=True)

    try:
        doc = fitz.open(pdf_path)
    except Exception as exc:
        raise PDFExtractionError(f"Cannot open PDF '{pdf_path}': {exc}") from exc

    documents: list[Document] = []

    for page_num, page in enumerate(doc):
        meta_base = {"source": Path(pdf_path).name, "page": page_num + 1}

        # ---- Text ----------------------------------------------------------------
        text = page.get_text("text").strip()
        if text:
            chunks = _splitter.create_documents(
                [text], metadatas=[{**meta_base, "type": "text"}]
            )
            documents.extend(chunks)

        # ---- Images --------------------------------------------------------------
        for img_idx, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            base_image = doc.extract_image(xref)
            w, h = base_image["width"], base_image["height"]
            if w < IMAGE_MIN_PX or h < IMAGE_MIN_PX:
                continue

            img_path = str(
                image_dir / f"p{page_num + 1}_img{img_idx + 1}.{base_image['ext']}"
            )
            Path(img_path).write_bytes(base_image["image"])

            description = describe_image(img_path)

            documents.append(
                Document(
                    page_content=description,
                    metadata={
                        **meta_base,
                        "type": "image",
                        "image_path": img_path,
                        "size": f"{w}x{h}",
                    },
                )
            )

        # ---- Tables --------------------------------------------------------------
        try:
            for table in page.find_tables().tables:
                rows = table.extract()
                if not rows:
                    continue

                md = _table_to_markdown(rows)
                summary = summarize_table(md)

                documents.append(
                    Document(
                        page_content=summary,
                        metadata={
                            **meta_base,
                            "type": "table",
                            "markdown": md,
                            "rows": len(rows),
                        },
                    )
                )
        except AttributeError:
            # find_tables() requires PyMuPDF ≥ 1.23; silently skip on older versions.
            pass

    doc.close()
    return documents


class VectorStore:
    """
    Manages the Qdrant collection lifecycle:
    - Ensures the collection exists (creates it on first run).
    - Embeds and upserts Documents in batches.
    """

    def __init__(self) -> None:
        self.client = QdrantClient(url=QDRANT_URL_CLOUD, api_key=QDRANT_API_KEY)
        self.embedder = Embedder()
        self._ensure_collection_exists()

    def _ensure_collection_exists(self) -> None:
        if self.client.collection_exists(collection_name=COLLECTION_NAME):
            return

        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config={
                "dense": VectorParams(size=DENSE_VECTOR_SIZE, distance=Distance.COSINE)
            },
            sparse_vectors_config={"sparse": SparseVectorParams()},
        )
        # First-time bootstrap: ingest the default PDF immediately.
        self.save_in_vector_store(FILE_PATH)

    def _build_points(
        self,
        batch_docs: list[Document],
        dense_embeddings: list,
        sparse_embeddings: list,
    ) -> list[PointStruct]:
        return [
            PointStruct(
                id=str(uuid.uuid4()),
                vector={
                    "dense": dense_embeddings[j].tolist(),
                    "sparse": sparse_embeddings[j],
                },
                payload={
                    "text": batch_docs[j].page_content,
                    **batch_docs[j].metadata,
                },
            )
            for j in range(len(batch_docs))
        ]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def save_in_vector_store(self, pdf_path: str) -> None:
        """
        Extract, embed, and upsert all content from a PDF into Qdrant.

        Args:
            pdf_path: Path to the source PDF file.

        Raises:
            PDFExtractionError: If extraction fails.
            VectorStoreError:   If Qdrant upsert fails.
        """
        docs = extract(pdf_path)

        for i in range(0, len(docs), BATCH_SIZE):
            batch_docs = docs[i : i + BATCH_SIZE]
            batch_texts = [doc.page_content for doc in batch_docs]

            dense_embeddings = self.embedder.encoder(chunk_list=batch_texts)
            sparse_embeddings = self.embedder.get_sparse_embeddings(texts=batch_texts)

            points = self._build_points(batch_docs, dense_embeddings, sparse_embeddings)

            try:
                self.client.upsert(collection_name=COLLECTION_NAME, points=points)
            except Exception as exc:
                raise VectorStoreError(
                    f"Qdrant upsert failed for batch {i}–{i + len(batch_docs)}: {exc}"
                ) from exc

    def close(self) -> None:
        self.client.close()


if __name__ == "__main__":
    vector_store = VectorStore()
    try:
        vector_store.save_in_vector_store("data/pdfs/cricket_rag_final.pdf")
    finally:
        vector_store.close()
