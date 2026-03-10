from sentence_transformers import SentenceTransformer


class Emberdder:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def encoder(self, chunk_list: list[str]) ->list:
        vectors = self.model.encode(chunk_list)
        return vectors



if __name__ == "__main__":
    data = [
    "Artificial intelligence is the simulation of human intelligence.",
    "Machine learning is a subset of AI.",
]

    emberder = Emberdder()
    emberder.encoder(chunk_list=data)
    # print(emberder.encoder(chunk_list=data))
