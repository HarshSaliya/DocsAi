# colab_upload.py
# !pip install qdrant-client langchain-text-splitters pypdf torch transformers fastembed

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, SparseVector, SparseVectorParams
from transformers import AutoTokenizer, AutoModel
import torch
import torch.nn.functional as F
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from fastembed import SparseTextEmbedding
import re


# ---- connect to qdrant cloud ----
client = QdrantClient(
    url="https://9575cb5c-e7d2-4a81-bd34-24cb01b47115.us-west-1-0.aws.cloud.qdrant.io:6333",
    api_key="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.kZmIsMA5X5olmGG36gKKZ6cjgYLOpdpc4aLGElIUwS4",
)

# ---- load models ----
model_name = "BAAI/bge-large-en"
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModel.from_pretrained(model_name).to("cuda")
sparse_model = SparseTextEmbedding(model_name="Qdrant/bm25")

def get_embeddings(texts: list[str]) -> list:
    encoded = tokenizer(texts, padding=True, truncation=True, return_tensors="pt").to("cuda")
    with torch.no_grad():
        output = model(**encoded)
    embeddings = output.last_hidden_state.mean(dim=1)
    embeddings = F.normalize(embeddings, p=2, dim=1)
    return embeddings.cpu().tolist()

def get_sparse_embeddings(texts: list[str]) -> list[SparseVector]:
    embeddings = list(sparse_model.embed(texts))
    return [
        SparseVector(
            indices=e.indices.tolist(),
            values=e.values.tolist()
        )
        for e in embeddings
    ]

class PdfProcessor:
    def __init__(self, pdf_path: str) -> None:
        self.pdf_path = pdf_path

    def extract_text(self):
        reader = PdfReader(self.pdf_path)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text

    def _clean_text(self, text: str) -> str:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def split_into_chunks(self, text: str, chunk_size: int = 500, chunk_overlap: int = 80) -> list[str]:
        text = self._clean_text(text)
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""]
        )
        return text_splitter.split_text(text)

pdf_processor = PdfProcessor("/content/finedge_report_2023.pdf")
text = pdf_processor.extract_text()
chunks = pdf_processor.split_into_chunks(text)
print(f"Total chunks: {len(chunks)}")

# ---- create collection ----
COLLECTION_NAME = "finedge_BIIA_sparse"
DIMENSION = 1024

if not client.collection_exists(COLLECTION_NAME):
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config={"dense": VectorParams(size=DIMENSION, distance=Distance.COSINE)},
        sparse_vectors_config={
            "sparse": SparseVectorParams()  # Corrected from SparseVector()
        }
    )

# ---- embed and store ----
BATCH_SIZE = 32
for i in range(0, len(chunks), BATCH_SIZE):
    batch = chunks[i:i+BATCH_SIZE]
    dense_embeddings = get_embeddings(batch)
    sparse_embeddings = get_sparse_embeddings(batch)

    points = [
        PointStruct(
            id=i + j,
            vector={
                "dense": dense_embeddings[j],
                "sparse": sparse_embeddings[j]
            },
            payload={"text": batch[j]}
        )
        for j in range(len(batch))
    ]

    client.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"Stored chunks {i} to {i+len(batch)}")

print("All chunks stored successfully!")