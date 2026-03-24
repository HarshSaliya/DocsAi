from app.store.qdrant_store import VectorStore
from app.llm import Llm
from app.core.config import COLLECTION_NAME
from qdrant_client.models import Prefetch, FusionQuery, Fusion, SparseVector

class RagPipeline:
    def __init__(self, vector_store: VectorStore | None = None):
        self.vector_store = vector_store or VectorStore()
        self.llm = Llm()

    def ask(self, question: str) -> str:
        # 1. Preprocess 
        questions = self.llm.preprocess_query(question)
        print("DEBUGGGG", question)
        
        # 2. Retrieve relevant chunks for ALL sub-questions
        all_context_chunks = set()
        
        for q in questions:
            # Get query vector for this sub-question
            dense_vectors = self.vector_store.embedder.encoder(chunk_list=[q])[0]
            sparse_result = list(self.vector_store.embedder.sparse_model.embed([q]))[0]
            sparse_vector = SparseVector(
                indices=sparse_result.indices.tolist(),
                values=sparse_result.values.tolist()
            )
        
            # Search using the named "dense" vector (collection uses named vectors)
            search_results = self.vector_store.client.query_points(
                collection_name=COLLECTION_NAME,
                prefetch=[
                    Prefetch(
                        query=dense_vectors,
                        using="dense",
                        limit=5,
                    ),
                    Prefetch(
                        query=sparse_vector,
                        using="sparse",
                        limit=5,
                    ),
                ],
                query=FusionQuery(fusion=Fusion.RRF),
                limit=15,
                # score_threshold=0.70,
                with_payload=True,
            ).points

            # Add unique chunks to context pool
            for result in search_results:
                all_context_chunks.add(result.payload['text'])
                print(f"Score: {result.score:.4f} | {result.payload['text'][:80]}")

        
        # Combine unique chunks into a single context string
        context = "\n\n".join([f"- {text}" for text in all_context_chunks])
        
        # 3. Get Answer (1 API Call) - Answers all sub-questions at once
        answer = self.llm.get_answer(context=context, question=questions)
        return answer
