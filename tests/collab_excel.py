# collab_excel_upload.py
# Run this block first in Colab:
# !pip install pandas openpyxl qdrant-client transformers torch fastembed

import pandas as pd
from pathlib import Path
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, SparseVectorParams, SparseVector
from transformers import AutoTokenizer, AutoModel
import torch
import torch.nn.functional as F
from fastembed import SparseTextEmbedding
import uuid

# ---- 1. EXCEL PARSER (Smart Metadata Detection) ----
class ExcelParser:
    def __init__(self, file_path: str, metadata_cols: list | None = None):
        self.file_path = file_path
        self.metadata_cols = metadata_cols or []

    def detect_metadata_columns(self, df: pd.DataFrame) -> list:
        detected = []
        total_rows = len(df)
        if total_rows == 0:
            return list(df.columns)
            
        for col in df.columns:
            dtype = df[col].dtype
            if pd.api.types.is_bool_dtype(dtype) or pd.api.types.is_datetime64_any_dtype(dtype) or pd.api.types.is_numeric_dtype(dtype):
                detected.append(col)
                continue
                
            num_unique = df[col].nunique()
            unique_ratio = num_unique / total_rows if total_rows > 0 else 0
            
            sample = df[col].dropna().astype(str).head(100)
            if len(sample) > 0:
                avg_len = sample.str.len().mean()
                is_category = (unique_ratio <= 0.3 or num_unique < 20) and avg_len < 50
                is_short_id = avg_len < 30
                if is_category or is_short_id:
                    detected.append(col)
        return detected

    def get_adaptive_batch_size(self, total_rows: int) -> int:
        if total_rows < 1000:
            return 1
        if total_rows < 10000:
            return 10
        if total_rows < 50000:
            return 20
        return 30

    def split_excel(self) -> list[dict]:
        path = Path(self.file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        sheets = {"default": pd.read_csv(self.file_path)} if self.file_path.endswith(".csv") else pd.read_excel(self.file_path, sheet_name=None)
        docs = []

        for sheet_name, df in sheets.items():
            df = df.dropna(how="all").fillna("")
            total_rows = len(df)
            total_cols = len(df.columns)
            print(f"Processing Sheet: {sheet_name} | Rows: {total_rows} | Columns: {total_cols}")
            
            rows_per_chunk = self.get_adaptive_batch_size(total_rows)
            smart_metadata_cols = self.detect_metadata_columns(df)
            final_metadata_cols = set(list(smart_metadata_cols) + self.metadata_cols)

            all_rows = df.to_dict(orient="records")
            for i in range(0, total_rows, rows_per_chunk):
                batch_rows = all_rows[i : i + rows_per_chunk]
                batch_texts = []
                start_row = i + 2
                end_row = i + len(batch_rows) + 1
                representative_row = batch_rows[0]

                for idx, row in enumerate(batch_rows):
                    row_items = [f"Row {start_row + idx}:"]
                    for col, val in row.items():
                        val_str = str(val).strip()
                        if val_str:
                            row_items.append(f"{col}: {val_str}")
                    batch_texts.append(" ".join(row_items))
                
                combined_text = "\n".join(batch_texts)
                metadata = {
                    "source": path.name,
                    "sheet_name": sheet_name,
                    "row_range": f"{start_row}-{end_row}"
                }
                
                for m_col in final_metadata_cols:
                    if m_col in representative_row:
                        val = representative_row[m_col]
                        if pd.notna(val) and str(val).strip() != "":
                            metadata[m_col.lower()] = val

                if combined_text:
                    docs.append({
                        "text": f"[File: {path.name} | Sheet: {sheet_name} | Rows: {start_row}-{end_row}]\n{combined_text}",
                        "metadata": metadata
                    })
        return docs


# ---- 2. CONNECT TO QDRANT CLOUD ----
client = QdrantClient(
    url="https://9575cb5c-e7d2-4a81-bd34-24cb01b47115.us-west-1-0.aws.cloud.qdrant.io:6333",
    api_key="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.kZmIsMA5X5olmGG36gKKZ6cjgYLOpdpc4aLGElIUwS4",
)

# ---- 3. LOAD EMBEDDINGS MODELS ----
print("Loading Models...")
model_name = "BAAI/bge-large-en"
tokenizer = AutoTokenizer.from_pretrained(model_name)
device = "cuda" if torch.cuda.is_available() else "cpu"
model = AutoModel.from_pretrained(model_name).to(device)
sparse_model = SparseTextEmbedding(model_name="Qdrant/bm25")

def get_embeddings(texts: list[str]) -> list:
    encoded = tokenizer(texts, padding=True, truncation=True, return_tensors="pt").to(device)
    with torch.no_grad():
        output = model(**encoded)
    embeddings = output.last_hidden_state.mean(dim=1)
    embeddings = F.normalize(embeddings, p=2, dim=1)
    return embeddings.cpu().tolist()

def get_sparse_embeddings(texts: list[str]) -> list[SparseVector]:
    embeddings = list(sparse_model.embed(texts))
    return [SparseVector(indices=e.indices.tolist(), values=e.values.tolist()) for e in embeddings]


if __name__ == "__main__":
    # Upload your file to colab and provide path
    FILE_PATH = "/content/your_data.xlsx" 
    
    # ---- 4. PARSE EXCEL FILE ----
    try:
        parser = ExcelParser(FILE_PATH)
        chunks = parser.split_excel()
        print(f"Total rows successfully parsed: {len(chunks)}")
    except FileNotFoundError:
        print(f"ERROR: Please upload {FILE_PATH} to Google Colab first!")
        exit(1)

    # ---- 5. CREATE COLLECTION ----
    COLLECTION_NAME = "excel_data_sparse"
    DIMENSION = 1024

    if not client.collection_exists(COLLECTION_NAME):
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config={"dense": VectorParams(size=DIMENSION, distance=Distance.COSINE)},
            sparse_vectors_config={"sparse": SparseVectorParams()}
        )
        print(f"Created new collection: {COLLECTION_NAME}")

    # ---- 6. EMBED AND STORE ----
    BATCH_SIZE = 32
    print("Starting vector embedding and upload...")
    
    for i in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[i:i+BATCH_SIZE]
        texts = [item["text"] for item in batch]
        metadatas = [item["metadata"] for item in batch]
        
        dense_embeddings = get_embeddings(texts)
        sparse_embeddings = get_sparse_embeddings(texts)

        points = [
            PointStruct(
                id=str(uuid.uuid4()), # We use uuid instead of index to prevent overwriting
                vector={
                    "dense": dense_embeddings[j],
                    "sparse": sparse_embeddings[j]
                },
                payload={"text": texts[j], "metadata": metadatas[j]}
            )
            for j in range(len(batch))
        ]

        client.upsert(collection_name=COLLECTION_NAME, points=points)
        print(f"Stored chunks {i} to {i+len(batch)}")

    print(f"All {len(chunks)} Excel rows successfully stored in Qdrant!")
