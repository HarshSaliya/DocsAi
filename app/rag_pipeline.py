from app.vector_store import VectorStore
from app.llm import Llm
from app.config import COLLECTION_NAME

class RagPipeline:
    def __init__(self):
        self.vector_store = VectorStore()
        self.llm = Llm()

    def ask(self, question: str) -> str:
        #Convert user question into vector
        query_vector = self.vector_store.embedder.encoder(chunk_list=[question])[0]
        
        #Search database for relevant chunks
        search_results = self.vector_store.client.query_points(
            collection_name=COLLECTION_NAME, 
            query=query_vector, 
            limit=20,
            score_threshold=0.75,
            with_payload=True
        ).points

        # Qdrant client already returns results sorted by score in descending order (highest score first)
        # So we just take the first 3 results
        top_chunks = search_results[:8]

        # Combine chunks into a single context string
        context = ""
        for result in top_chunks:
            print(f"Score: {result.score:.4f} | Chunk: {result.payload['text'][:100]}")
            context += f"- {result.payload['text']}\n\n"
            
        print(f"--- Retrieved Context ---\n{context}\n")

        
        # 4. Pass the context and the question to the LLM
        answer = self.llm.get_answer(context=context, question=question)
        
        return answer
