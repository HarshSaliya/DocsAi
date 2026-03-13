from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from app.pdf_processor import PdfProcessor
from app.embedder import Embedder
from app.config import FILE_PATH, QDRANT_URL, COLLECTION_NAME , QDRANT_API_KEY, QDRANT_URL_CLOUD

class VectorStore:
    def __init__(self) -> None:
        # self.client = QdrantClient(url=QDRANT_URL)
        print("this const is calling.........")
        self.client = QdrantClient(url=QDRANT_URL_CLOUD, api_key=QDRANT_API_KEY)
        self.embedder = Embedder()
        self._ensure_collection_exists()
        print("$$$$$$$$$$$$$$$$$$$$4", self.client)

    def _ensure_collection_exists(self) -> None:
        if not self.client.collection_exists(collection_name=COLLECTION_NAME):
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
            )
            # Automatically parse and insert if we created a new DB.
            print(f"Collection {COLLECTION_NAME} created. Parsing PDF and ingesting...")
            self.save_in_vector_store(FILE_PATH)

    def save_in_vector_store(self, pdf_path):
        pdf_processor = PdfProcessor(pdf_path)
        text = pdf_processor.extract_text()
        chunks = pdf_processor.split_into_chunks(text)
        vector_chunk = self.embedder.encoder(chunk_list=chunks)

        # Use PointStruct and upsert to explicitly store vectors and payload chunks
        points = [
            PointStruct(
                id=i,
                vector=embedding,
                payload={"text": chunk}
            )
            for i, (chunk, embedding) in enumerate(zip(chunks, vector_chunk), start=1)
        ]

        self.client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )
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