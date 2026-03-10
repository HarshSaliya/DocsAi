# from qdrant_client import QdrantClient
# from qdrant_client.models import Distance, VectorParams
# from pdf_processor import PdfProcessorp


# class VectorStore:
#     def __init__(self):
#         self.client = QdrantClient(path="qdrant_storage")

#     def save_in_vector_store(self, pdf_path):
#         pdf_processor = PdfProcessor(pdf_path)
#         text = pdf_processor.extract_text()
#         chunks = pdf_processor.split_into_chunks(text)
        
#         if not self.client.collection_exists(collection_name="pdf_collection"):
#             self.client.create_collection(
#                 collection_name="pdf_collection",
#                 vectors_config=VectorParams(size=1536, distance=Distance.COSINE),
#             )

#         self.client.add(
#             collection_name="pdf_collection",
#             ids=[i for i in range(1, len(chunks) + 1)], 
#             documents=chunks
#         )


# if __name__ == "__main__":
#     vector_store = VectorStore()
#     vector_store.save_in_vector_store("pdfs/laws.pdf")



from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from pdf_processor import PdfProcessor
from embedder import Emberdder
import random


class VectorStore:
    def __init__(self):
        self.client = QdrantClient(url="http://localhost:6333")
        self.emberdder = Emberdder()

    def save_in_vector_store(self, pdf_path):
        pdf_processor = PdfProcessor(pdf_path)
        text = pdf_processor.extract_text()
        chunks = pdf_processor.split_into_chunks(text)
        
        
        if not self.client.collection_exists(collection_name="pdf_collection"):
            self.client.create_collection(
                collection_name="cricket_laws",
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )

        vector_chunk = self.emberdder.encoder(chunk_list=chunks)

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
            collection_name="cricket_laws",
            points=points
        )
        print(f"Successfully saved {len(chunks)} chunks to Vector Store.")

    def close(self):
        self.client.close()


if __name__ == "__main__":
    vector_store = VectorStore()
    try:
        vector_store.save_in_vector_store("pdfs/laws.pdf")
    finally:
        vector_store.close()

