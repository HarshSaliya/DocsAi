from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from qdrant_client.models import VectorParams, Distance, PointStruct


class Emberdder:

    def __init__(self):
        self.model =SentenceTransformer("all-MiniLM-L6-v2")

    def encoder(self, chunk_list):
        vectors = self.model.encode(chunk_list)
        return vectors
        
    # def     
    #     embedding = self.model.encode("what is AI ?")
    #     print("ANS", embedding)
    #     return embedding

data =   ["Artificial intelligence is the simulation of human intelligence.",
    "Machine learning is a subset of AI."]

if __name__ == "__main__":
    emberder = Emberdder()
    emberder.encoder(chunk_list=data)
    # print(emberder.encoder(chunk_list=data))