from v1.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()

    question = "Looking at the bar chart on Page 10, which player has the lowest runs and approximately how many runs did they score? Also which color represents Pakistan players?"
    # question = "How did Apple's services revenue perform in 2023 compared to 2022?"

    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question)
    
    print("\n--- AI Answer ---")
    print(final_answer)

