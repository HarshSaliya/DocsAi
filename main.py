from rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()
    
    question = "when Non-striker leaving ground erly ?"
    
    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question)
    
    print("\n--- AI Answer ---")
    print(final_answer)
