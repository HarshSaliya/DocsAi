import os

# You may need to install python-dotenv if you haven't: pip install python-dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_URL_CLOUD = os.getenv("QDRANT_URL_CLOUD")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
FILE_PATH = "media/excel/ipl_2025_deliveries.xls"
COLLECTION_NAME = "ipl2025_sql"
DB_TABLE_NAME = "ipl_2025_deliveries"
# EMBEDDER_MODEL = "Qwen/Qwen3-Embedding-0.6B"
# EMBEDDER_MODEL = "all-MiniLM-L6-v2"
EMBEDDER_MODEL = "BAAI/bge-large-en"
SPARSE_MODEL = "Qdrant/bm25"
# API_KEY_MODEL="meta-llama/llama-3-8b-instruct"
API_KEY_MODEL="llama-3.3-70b-versatile"

# print("HERE is Some data :::", QDRANT_URL_CLOUD)
PG_HOST= os.getenv("PG_HOST")
PG_PORT= os.getenv("PG_PORT")
PG_DATABASE= os.getenv("PG_DATABASE")
PG_USER= os.getenv("PG_USER")
PG_PASSWORD= os.getenv("PG_PASSWORD")
