from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, SparseVectorParams
from v1.pdf_processor import PdfProcessor
from v1.embedder import Embedder
from v1.config import FILE_PATH, QDRANT_URL, COLLECTION_NAME , QDRANT_API_KEY, QDRANT_URL_CLOUD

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
        from v1.smart_processor import SmartChunkProcessor
        processor = SmartChunkProcessor(pdf_path)
        processed_chunks = processor.extract_and_process_chunks()
        
        # processed_chunks is a list of dicts: {"text": ..., "type": ...}
        print(f"Total chunks to embed: {len(processed_chunks)}")

        for i in range(0, len(processed_chunks), BATCH_SIZE):
            batch = processed_chunks[i : i + BATCH_SIZE]
            texts = [item["text"] for item in batch]
            types = [item["type"] for item in batch]
            
            dense_embeddings = self.embedder.encoder(chunk_list=texts)
            sparse_embeddings = self.embedder.get_sparse_embeddings(texts=texts)

            points = [
                PointStruct(
                    id=i + j,
                    vector={
                        "dense": dense_embeddings[j].tolist(),
                        "sparse": sparse_embeddings[j],
                    },
                    payload={
                        "text": texts[j],
                        "type": types[j],
                    },
                )
                for j in range(len(batch))
            ]

            self.client.upsert(collection_name=COLLECTION_NAME, points=points)
            print(f"Stored chunks {i} to {i + len(batch)}")

        print(f"Successfully saved {len(processed_chunks)} chunks to Vector Store.")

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