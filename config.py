import os

# You may need to install python-dotenv if you haven't: pip install python-dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "") # Assuming OpenAI for 1536 dim embeddings
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
FILE_PATH = "pdfs/laws.pdf"
COLLECTION_NAME = "cricket_laws"