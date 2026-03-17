from app.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()

    question = "Which segment had the highest revenue growth in FY 2023, and what drove it?"
    # question = "How did Apple's services revenue perform in 2023 compared to 2022?"

    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question)
    
    print("\n--- AI Answer ---")
    print(final_answer)

