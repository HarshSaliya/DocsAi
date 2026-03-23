from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, SparseVectorParams
from app.parsers.pdf_parser import PdfProcessor
from app.models.embedder import Embedder
from app.core.config import FILE_PATH, COLLECTION_NAME , QDRANT_API_KEY, QDRANT_URL_CLOUD

class VectorStore:
    def __init__(self) -> None:
        # self.client = QdrantClient(url=QDRANT_URL)
        print("this const is calling.........")
        self.client = QdrantClient(url=QDRANT_URL_CLOUD, api_key=QDRANT_API_KEY, timeout=60)
        self.embedder = Embedder()
        self._ensure_collection_exists()
        print("$$$$$$$$$$$$$$$$$$$$4", self.client)

    def _ensure_collection_exists(self) -> None:
        if not self.client.collection_exists(collection_name=COLLECTION_NAME):
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config={"dense": VectorParams(size=1024, distance=Distance.COSINE)},
                sparse_vectors_config={
                    "sparse": SparseVectorParams()
                }
            )
            # Automatically parse and insert if we created a new DB.
            print(f"Collection {COLLECTION_NAME} created. Parsing PDF and ingesting...")
            self.save_in_vector_store(FILE_PATH)

    def save_in_vector_store(self, pdf_path: str) -> None:
        BATCH_SIZE = 32
        pdf_processor = PdfProcessor(pdf_path)
        text = pdf_processor.extract_text_docling()
        chunks = pdf_processor.split_into_chunks(text)
        print(f"Total chunks to embed: {len(chunks)}")

        for i in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[i : i + BATCH_SIZE]
            dense_embeddings = self.embedder.encoder(chunk_list=batch)
            sparse_embeddings = self.embedder.get_sparse_embeddings(texts=batch)

            points = [
                PointStruct(
                    id=i + j,
                    vector={
                        "dense": dense_embeddings[j].tolist(),
                        "sparse": sparse_embeddings[j],
                    },
                    payload={"text": batch[j]},
                )
                for j in range(len(batch))
            ]

            self.client.upsert(collection_name=COLLECTION_NAME, points=points)
            print(f"Stored chunks {i} to {i + len(batch)}")

        print(f"Successfully saved {len(chunks)} chunks to Vector Store.")

    def close(self):
        self.client.close()


if __name__ == "__main__":
    vector_store = VectorStore()
    try:
        vector_store.save_in_vector_store(FILE_PATH)
    finally:
        vector_store.close()



#  add agentic rag insted of simple search alog
#  insted of langchain use textsplitter lib  becuase langchain is to big
#  open vector key use