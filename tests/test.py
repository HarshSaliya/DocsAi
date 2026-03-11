# from qdrant_client import QdrantClient
# from qdrant_client.models import Distance, VectorParams, PointStruct

# client = QdrantClient(url="http://localhost:6333")

# print(client)


# client.create_collection(
#     collection_name="test_collection",
#     vectors_config=VectorParams(size=4, distance=Distance.DOT),
# )


# operation_info = client.upsert(
#     collection_name="test_collection",
#     wait=True,
#     points=[
#         PointStruct(id=1, vector=[0.05, 0.61, 0.76, 0.74], payload={"city": "Berlin"}),
#         PointStruct(id=2, vector=[0.19, 0.81, 0.75, 0.11], payload={"city": "London"}),
#         PointStruct(id=3, vector=[0.36, 0.55, 0.47, 0.94], payload={"city": "Moscow"}),
#         PointStruct(id=4, vector=[0.18, 0.01, 0.85, 0.80], payload={"city": "New York"}),
#         PointStruct(id=5, vector=[0.24, 0.18, 0.22, 0.44], payload={"city": "Beijing"}),
#         PointStruct(id=6, vector=[0.35, 0.08, 0.11, 0.44], payload={"city": "Mumbai"}),
#     ],
# )

# print(operation_info)

# search_result = client.query_points(
#     collection_name="test_collection",
#     query=[0.2, 0.1, 0.9, 0.7],
#     with_payload=False,
#     limit=3
# ).points

# print(search_result)


# convert into chunks and save in db
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from qdrant_client.models import VectorParams, Distance, PointStruct

model = SentenceTransformer("all-MiniLM-L6-v2")

client = QdrantClient(url="http://localhost:6333")

chunk_list = [
    "Artificial intelligence is the simulation of human intelligence.",
    "Machine learning is a subset of AI."]

# vectors = model.encode(chunk_list)

# if not client.collection_exists("pdf_chunks"):
#     client.create_collection(
#         collection_name="pdf_chunks", vectors_config=VectorParams(size=384, distance=Distance.COSINE)
#     )

# points = []

# for i, text_chunk in enumerate(chunk_list):
#     points.append(
#         PointStruct(
#             id=i + 1,  # Generate a unique ID (1, 2, etc.)
#             vector=vectors[i],
#             payload={"text": text_chunk}
#         )
#     )

# client.upsert(
#     collection_name="pdf_chunks",
#     points=points
# )
print("Successfully inserted points into Qdrant!")

query = "What is AI?"

query_vector = model.encode(query)

res = client.query_points(collection_name="pdf_chunks", query=query_vector, limit=3).points

for r in res:
    print(r.payload["text"])