from sentence_transformers import SentenceTransformer
from app.core.config import EMBEDDER_MODEL , SPARSE_MODEL
from qdrant_client.models import SparseVector
from fastembed import SparseTextEmbedding


class Embedder:
    def __init__(self):
        self.model = SentenceTransformer(EMBEDDER_MODEL)
        self.sparse_model = SparseTextEmbedding(model_name=SPARSE_MODEL)

    def encoder(self, chunk_list: list[str]) -> list:
        vectors = self.model.encode(chunk_list, normalize_embeddings=True)
        return vectors
    
    # generate sparse vectors for a batch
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
    # print(embedder.encoder(chunk_list=data))

