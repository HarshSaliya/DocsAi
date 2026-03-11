import os
from dotenv import load_dotenv
from groq import Groq
from app.config import GROQ_API_KEY


class Llm:

    def __init__(self):
        load_dotenv()
        self.client = Groq(api_key=GROQ_API_KEY)

    def get_answer(self, context: str, question: str) -> str:
        prompt = f"""Use the following pieces of context to answer the question at the end.
        If you don't know the answer, just say that you don't know, don't try to make up an answer.
        Context: {context} Question:{question}
        Answer:"""

        response = self.client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )

        return response.choices[0].message.content
