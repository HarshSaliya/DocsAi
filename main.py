from app.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()

    # question = "tell me about bat size limit and  Lunch or tea interval  and when team can do FOLLOW-ON to other team?"
    question = "What is the bat size limit in cricket?"

    
    print(f"QUESTION: {question}\n")
    
    final_answer = pipeline.ask(question.lower())
    
    print("\n--- AI Answer ---")
    print(final_answer)
