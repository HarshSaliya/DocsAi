from vector_store import VectorStore
from embedder import Emberdder
from llm import Llm
from config import COLLECTION_NAME

class RagPipeline:
    def __init__(self):
        self.vector_store = VectorStore()
        self.embedder = Emberdder()
        self.llm = Llm()

    def ask(self, question: str) -> str:
        #Convert user question into vector
        query_vector = self.embedder.encoder(chunk_list=[question])[0]
        
        #Search database for relevant chunks
        search_results = self.vector_store.client.query_points(
            collection_name=COLLECTION_NAME, 
            query=query_vector, 
            limit=5
        ).points

        
        #Combine chunks into a single context string
        context = ""
        for result in search_results:
            context += f"- {result.payload['text']}\n\n"
            
        print(f"--- Retrieved Context ---\n{context}\n")

        # 4. Pass the context and the question to the LLM
        answer = self.llm.get_answer(context=context, question=question)
        
        return answer
