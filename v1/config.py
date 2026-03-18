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
QDRANT_URL_CLOUD = os.getenv("QDRANT_URL_CLOUD")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
FILE_PATH = "data/pdfs/cricket_rag_final.pdf"
COLLECTION_NAME = "BIIA_cricket_State_chart"
# COLLECTION_NAME = "BIIA_llm_pypdf2"
# EMBEDDER_MODEL = "Qwen/Qwen3-Embedding-0.6B"
# EMBEDDER_MODEL = "all-MiniLM-L6-v2"
EMBEDDER_MODEL = "BAAI/bge-large-en"
SPARSE_MODEL = "Qdrant/bm25"
# API_KEY_MODEL="meta-llama/llama-3-8b-instruct"
API_KEY_MODEL="llama-3.3-70b-versatile"


# print("HERE is Some data :::", GROQ_API_KEY)