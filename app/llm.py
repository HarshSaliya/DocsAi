import os
from dotenv import load_dotenv
from groq import Groq
from openai import OpenAI
from app.config import GROQ_API_KEY ,OPENAI_API_KEY, API_KEY_MODEL


class Llm:

    def __init__(self):
        load_dotenv()
        self.client = Groq(api_key=GROQ_API_KEY)
        # self.client = OpenAI(
        #     api_key=OPENAI_API_KEY,
        #     base_url="https://openrouter.ai/api/v1"
        # )

    def preprocess_query(self, question: str) -> list[str]:
        """
        Fixes spelling/grammar and decomposes the question into sub-questions in one API call.
        """
        response = self.client.chat.completions.create(
            model=API_KEY_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": """
                                Your task is to:
                                1. Fix any spelling or grammar issues in the user's question.
                                2. Break the question into independent sub-questions ONLY if they ask about genuinely different topics.
                                3. If the query is about a single topic, return it as a single-element list.
                                4. Return ONLY a JSON array of strings.
                                
                                Example Input: "tell me about bat size limit and Lunch or tea interval"
                                Example Output: ["What is the bat size limit?", "What are the rules regarding Lunch or tea intervals?"]
                                """
                },
                {"role": "user", "content": question}
            ],
            response_format={"type": "json_object"} #if "llama-3" in "llama-3.3-70b-versatile" else None
        )
        import json
        content = response.choices[0].message.content
        try:
            data = json.loads(content)
            # Handle if the model returns an object like {"questions": [...]} or directly a list
            if isinstance(data, list):
                return data
            if isinstance(data, dict):
                for key in ["questions", "sub_questions", "queries"]:
                    if key in data and isinstance(data[key], list):
                        return data[key]
                return list(data.values())[0] if data else [question]
            return [question]
        except (json.JSONDecodeError, IndexError, KeyError):
            return [question]

    def get_answer(self, context: str, question: str | list[str]) -> str:
        """
        Generates an answer based on the provided context.
        If the question is a list of sub-questions, it asks the LLM to answer all of them in one response.
        """
        if isinstance(question, list):
            question_str = "\n".join([f"- {q}" for q in question])
            instruction = "Please answer each of the following sub-questions independently based on the context."
        else:
            question_str = question
            instruction = "Please answer the following question directly based on the context."

        prompt = f"""You are answering questions from the Laws of Cricket document.

                Rules:
                - Use ONLY the provided context.
                - Do NOT speculate.
                - Return a clear, formatted answer for each part of the question.
                - If the rule is clear, state the result directly.

                {instruction}

                Context:
                {context}

                Question(s):
                {question_str}

                Final Answer:
        Answer:"""

        response = self.client.chat.completions.create(
            model=API_KEY_MODEL,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.choices[0].message.content
