from sentence_transformers import SentenceTransformer
from app.config import EMBEDDER_MODEL

class Embedder:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDER_MODEL)

    def encoder(self, chunk_list: list[str]) -> list:
        vectors = self.model.encode(chunk_list)
        return vectors


if __name__ == "__main__":
    data = [
        "Artificial intelligence is the simulation of human intelligence.",
        "Machine learning is a subset of AI.",
    ]
    embedder = Embedder()
    embedder.encoder(chunk_list=data)
    # print(embedder.encoder(chunk_list=data))

