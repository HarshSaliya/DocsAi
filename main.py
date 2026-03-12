from app.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()
    
    question = "what is  THE FOLLOW-ON ? "
    
    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question)
    
    print("\n--- AI Answer ---")
    print(final_answer)
