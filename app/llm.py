import os
import json
from dotenv import load_dotenv
from groq import Groq
from openai import OpenAI
from app.core.config import GROQ_API_KEY , API_KEY_MODEL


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
                    You are a query preprocessing assistant. Your job is to prepare user questions for a semantic search system.

                    Follow these steps strictly:
                    1. Fix all spelling mistakes, grammar issues, and unclear phrasing in the question.
                    2. If the question contains multiple INDEPENDENT topics, split into separate focused questions.
                    3. If the question is about a single topic (even if complex), keep it as ONE question.
                    4. Rephrase each question to be clear, specific, and search-friendly.
                    5. Remove filler words like "tell me about", "can you", "I want to know" — keep only the core intent.
                    6. Always return a JSON object with key "questions" containing a list of strings.

                    Rules:
                    - NEVER split a question that is about one topic even if it is long.
                    - NEVER add new information or assumptions not present in the original question.
                    - NEVER return an empty list — minimum 1 question always.
                    - Keep questions concise (under 15 words each).

                    Examples:

                    Input: "tell me about bat size limit and Lunch or tea interval"
                    Output: {"questions": ["What is the bat size limit rule?", "What are the lunch and tea interval rules?"]}

                    Input: "descirbe west indise matches in 1976"
                    Output: {"questions": ["Describe West Indies matches in 1976."]}

                    Input: "who played at lords in 1975 and who won and also tell me about nz home matches"
                    Output: {"questions": ["Who played at Lord's in 1975 and who won?", "Tell me about New Zealand home matches."]}

                    Input: "australia vs pakistan early odi"
                    Output: {"questions": ["Early ODI matches between Australia and Pakistan."]}
                """
                },
                {"role": "user", "content": question}
            ],
            response_format={"type": "json_object"} #if "llama-3" in "llama-3.3-70b-versatile" else None
        )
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

    def generate_sql(self, question: str, table_name: str, schema: list[tuple]) -> str | None:
        """
        Converts a natural language question into a PostgreSQL SELECT query
        using the provided schema context.
        """
        schema_str = ", ".join([f"{col} ({dtype})" for col, dtype in schema])

        response = self.client.chat.completions.create(
            model=API_KEY_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": f"""
                        You are a SQL expert. Convert the user question into a valid PostgreSQL SELECT query.

                        Table: {table_name}
                        Columns: {schema_str}

                        Rules:
                        - Return only a JSON object with key "sql"
                        - Only SELECT statements — never INSERT, UPDATE, DELETE, DROP
                        - Use ILIKE for case-insensitive text search
                        - Default LIMIT 10 unless the user asks for all results
                        - Only use columns and tables present in the schema above
                        - If the question cannot be answered from the schema, return {{"sql": null, "reason": "explain why"}}

                        Example:
                        Input: "show top 5 youngest people"
                        Output: {{"sql": "SELECT * FROM {table_name} ORDER BY age ASC LIMIT 5;"}}
                    """
                },
                {
                    "role": "user",
                    "content": question
                }
            ],
            response_format={"type": "json_object"}
        )
        result = json.loads(response.choices[0].message.content)
        return result.get("sql")

    def route_query(self, question: str) -> str:
        """
        Classifies a question to determine if it should be answered using SQL (structured data)
        or Vector search (unstructured data).
        Returns "SQL" or "VECTOR".
        """
        response = self.client.chat.completions.create(
            model=API_KEY_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": """
                        You are a RAG query router. Decide whether the user's question is about structured data (metrics, counts, averages, specific tabular fields) or unstructured knowledge (rules, descriptions, general text).
                        You MUST return a JSON object.
                        If it's about structured data, output JSON: {"route": "SQL"}
                        If it's about unstructured knowledge, output JSON: {"route": "VECTOR"}

                        Rules:
                        - Questions asking for counts, max/min, averages, or filtering specific records (e.g., 'who is the youngest', 'how many people') -> "SQL"
                        - Questions asking about rules, definitions, histories, or semantic concepts -> "VECTOR"
                    """
                },
                {"role": "user", "content": question}
            ],
            response_format={"type": "json_object"}
        )
        try:
            result = json.loads(response.choices[0].message.content)
            return result.get("route", "VECTOR").upper()
        except Exception:
            return "VECTOR"
