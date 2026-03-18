from app.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()

    question = "metrics for January, February, and March, including data on users, revenue, and orders."
    # question = "How did Apple's services revenue perform in 2023 compared to 2022?"

    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question)
    
    print("\n--- AI Answer ---")
    print(final_answer)

