import os
from dotenv import load_dotenv
from groq import Groq
from openai import OpenAI
from v1.config import GROQ_API_KEY ,OPENAI_API_KEY, API_KEY_MODEL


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

    def classify_and_summarize_chunk(self, chunk: str, images_base64: list[str] = None) -> dict:
        """
        Classifies a markdown chunk into 'normal_text', 'table', 'chart', or 'diagram'.
        If 'table', outputs rows structurally. If 'chart' or 'diagram', gives a summary.
        Otherwise, leaves processed_text empty.
        Uses Vision models if images_base64 is provided.
        """
        sys_prompt = '''You are a data classification assistant.
        Analyze the following markdown text chunk extracted from a PDF.
        Classify it strictly into one of these types: "normal_text", "table", "chart", "diagram".

        Rules:
        - If it's a "table", provide a 'processed_text' preserving the table structure (e.g. Row 1: Col1=Val1, Col2=Val2).
        - If it's a "chart" or "diagram", provide a 'processed_text' with a short summary explaining the trend, insight, or visual content based on the provided image and text.
        - If it's "normal_text", set 'processed_text' to an empty string.

        Return ONLY a valid JSON object with this exact structure:
        {
            "classification": "<type>",
            "processed_text": "<processed_content>"
        }'''

        messages = [{"role": "system", "content": sys_prompt}]
        model_to_use = API_KEY_MODEL
        use_json_mode = True

        if images_base64 and len(images_base64) > 0:
            model_to_use = "llama-3.2-11b-vision-preview" # Standard groq vision model
            content_list = [{"type": "text", "text": chunk}]
            for b64 in images_base64:
                content_list.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64}"}
                })
            messages.append({"role": "user", "content": content_list})
            use_json_mode = False # Disable strict JSON mode as vision models may not support it
        else:
            messages.append({"role": "user", "content": chunk})

        try:
            kwargs = {
                "model": model_to_use,
                "messages": messages,
            }
            if use_json_mode:
                kwargs["response_format"] = {"type": "json_object"}
                
            response = self.client.chat.completions.create(**kwargs)
            content = response.choices[0].message.content
            
            import json
            content = content.replace("```json", "").replace("```", "").strip()
            return json.loads(content)
        except Exception as e:
            print(f"Error classifying chunk: {e}")
            return {"classification": "normal_text", "processed_text": ""}
