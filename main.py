from app.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()
    
    question = "What happens if the ball hits the boundary without touching the ground ?"
    
    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question)
    
    print("\n--- AI Answer ---")
    print(final_answer)
