from qdrant_client import QdrantClient
from app.config import COLLECTION_NAME, QDRANT_URL


cllient = QdrantClient(url=QDRANT_URL)

exist= cllient.collection_exists(collection_name=COLLECTION_NAME)
print(exist)