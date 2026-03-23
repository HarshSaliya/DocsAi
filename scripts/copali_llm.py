import fitz
from qdrant_client import QdrantClient
import numpy as np
from pathlib import Path
from PIL import Image
from byaldi import RAGMultiModalModel


#  STEP 1: Convert PDF pages → images
def pdf_to_images(pdf_path: str, output_dir: str = "pages") -> list[str]:
    """
    Opens a PDF and saves each page as a PNG image.
    Returns a list of saved image paths.
    """
    Path(output_dir).mkdir(exist_ok=True)
    doc = fitz.open(pdf_path)
    image_paths = []
 
    for page_num in range(len(doc)):
        page = doc[page_num]
 
        # mat controls resolution — 2.0 = 2x zoom = cleaner image for ColPali
        mat = fitz.Matrix(2.0, 2.0)
        pix = page.get_pixmap(matrix=mat)
 
        img_path = f"{output_dir}/page_{page_num + 1}.png"
        pix.save(img_path)
        image_paths.append(img_path)
        print(f"  Saved: {img_path}")
 
    doc.close()
    print(f"\n  Total pages extracted: {len(image_paths)}")
    return image_paths


#  STEP 2: Load ColPali model (via byaldi)
def load_colpali_model():
    """
    Loads the ColPali model using byaldi.
    First run will download the model weights (~5GB).
    Uses vidore/colpali-v1.2 by default.
    """
    print("\n  Loading ColPali model...")
    print("  (First run downloads ~5GB model weights, be patient)")
 
    model = RAGMultiModalModel.from_pretrained("vidore/colpali-v1.2")
 
    print("  Model loaded!")
    return model


def embed_pages(model, image_paths: list[str]) -> list[dict]:
    """
    Takes each page image and generates a ColPali embedding.
    ColPali uses a vision transformer — it "reads" the page visually,
    understanding layout, charts, tables, images all at once.
 
    Returns a list of dicts with:
      - page_num
      - image_path
      - embedding (numpy array)
    """
    print(f"\n  Embedding {len(image_paths)} pages with ColPali...")
    embedded_pages = []
 
    for i, img_path in enumerate(image_paths):
        image = Image.open(img_path).convert("RGB")
 
        # ColPali encodes the image into a multi-vector embedding
        # (this is the key difference from single-vector embedders)
        embedding = model.encode_image(image)
 
        # ColPali returns multi-vector (one vector per image patch)
        # For storing in ChromaDB we flatten to a single mean vector
        # In production you'd use a vector DB that supports multi-vector (Qdrant)
        mean_vector = np.mean(embedding.cpu().numpy(), axis=0).tolist()
 
        embedded_pages.append({
            "page_num": i + 1,
            "image_path": img_path,
            "embedding": mean_vector,
        })
 
        print(f"  Embedded page {i + 1}/{len(image_paths)}")
 
    return embedded_pages

from app.config import QDRANT_API_KEY, QDRANT_URL_CLOUD

def store_in_qdrant(embedded_pages: list[dict], collection_name: str = "pdf_pages"):
    """
    Stores embeddings + metadata in ChromaDB.
    ChromaDB runs fully locally — no server needed.
    Data persists to ./chroma_db folder on disk.
    """
    print(f"\n  Storing {len(embedded_pages)} embeddings in ChromaDB...")
 
    # PersistentClient saves to disk so data survives between runs
    client =QdrantClient(url=QDRANT_URL_CLOUD, api_key=QDRANT_API_KEY)
 
    # Delete existing collection if re-running (clean slate)
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass
 
    collection = client.create_collection(
        name=collection_name,
        # ChromaDB default is cosine similarity — good for embeddings
        metadata={"hnsw:space": "cosine"}
    )
 
    # Upsert all pages into the collection
    collection.add(
        ids=[f"page_{p['page_num']}" for p in embedded_pages],
        embeddings=[p["embedding"] for p in embedded_pages],
        metadatas=[{
            "page_num": p["page_num"],
            "image_path": p["image_path"],
        } for p in embedded_pages],
    )
 
    print(f"  Stored successfully in collection: '{collection_name}'")
    return collection


#  STEP 5: Query — search with plain text
# ─────────────────────────────────────────────
def query_pdf(model, collection, query_text: str, top_k: int = 3):
    """
    Takes a plain text query, embeds it with ColPali,
    then finds the most similar PDF pages in ChromaDB.
 
    This is the magic — ColPali maps text and image into
    the SAME vector space, so text query ↔ page image works.
    """
    print(f"\n  Query: '{query_text}'")
    print(f"  Searching top {top_k} matching pages...\n")
 
    # Embed the query text using ColPali's text encoder
    query_embedding = model.encode_query(query_text)
    query_vector = np.mean(query_embedding.cpu().numpy(), axis=0).tolist()
 
    # Search ChromaDB
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
    )
 
    # Print results
    for rank, (doc_id, metadata, distance) in enumerate(zip(
        results["ids"][0],
        results["metadatas"][0],
        results["distances"][0]
    )):
        score = round((1 - distance) * 100, 2)   # cosine distance → similarity %
        print(f"  Rank {rank + 1}:")
        print(f"    Page     : {metadata['page_num']}")
        print(f"    Image    : {metadata['image_path']}")
        print(f"    Similarity: {score}%")
        print()
 
    return results


if __name__ == "__main__":
 
    # ── Config ──────────────────────────────
    PDF_PATH = "data/pdfs/cricket_rag_final.pdf"        
    PAGES_DIR = "pdf_pages"         
    COLLECTION = "copali_BAAI"          
    # ────────────────────────────────────────
 
    print("=" * 50)
    print("  ColPali PDF Pipeline — Learning Mode")
    print("=" * 50)
 
    # 1. PDF → images
    print("\n[1] Extracting PDF pages as images...")
    image_paths = pdf_to_images(PDF_PATH, PAGES_DIR)
 
    # 2. Load model
    print("\n[2] Loading ColPali model...")
    model = load_colpali_model()
 
    # 3. Embed pages
    print("\n[3] Embedding pages...")
    embedded_pages = embed_pages(model, image_paths)
 
    # 4. Store in ChromaDB
    print("\n[4] Storing in ChromaDB...")
    collection = store_in_qdrant(embedded_pages, COLLECTION)
 
    # 5. Query examples
    print("\n[5] Running test queries...")
    print("-" * 50)
 
    query_pdf(model, collection, "show me the revenue chart")
    query_pdf(model, collection, "car specifications table")
    query_pdf(model, collection, "summary or conclusion")
 
    print("=" * 50)
    print("  Pipeline complete!")
    print("  ChromaDB saved to: ./chroma_db")
    print("  Page images saved to: ./" + PAGES_DIR)
    print("=" * 50)
 