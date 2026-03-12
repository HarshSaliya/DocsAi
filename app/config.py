import os

# You may need to install python-dotenv if you haven't: pip install python-dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "") 
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
FILE_PATH = "data/pdfs/laws.pdf"
COLLECTION_NAME = "cricket_laws_BAAI"
# EMBEDDER_MODEL = "Qwen/Qwen3-Embedding-0.6B"
# EMBEDDER_MODEL = "all-MiniLM-L6-v2"
EMBEDDER_MODEL = "BAAI/bge-large-en"