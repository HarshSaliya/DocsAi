import os
from dotenv import load_dotenv
from groq import Groq
from app.config import GROQ_API_KEY


class Llm:

    def __init__(self):
        load_dotenv()
        self.client = Groq(api_key=GROQ_API_KEY)

    def get_answer(self, context: str, question: str) -> str:
        prompt = f"""You are answering questions from the Laws of Cricket document.

                Rules:
                - Use ONLY the provided context.
                - Do NOT speculate.
                - Give a proper final answer.
                - If the rule is clear, state the result directly.

                Context:
                {context}

                Question:
                {question}

                Final Answer (depend on question sentence):
        Answer:"""

        response = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )

        return response.choices[0].message.content
