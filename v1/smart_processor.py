import json
from v1.pdf_processor import PdfProcessor
from v1.llm import Llm
from typing import List, Dict

class SmartChunkProcessor:
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.pdf_processor = PdfProcessor(pdf_path)
        self.llm = Llm()

    def extract_and_process_chunks(self) -> List[Dict]:
        """
        Extract chunks and run each through the LLM for classification and summarization.
        Returns a list of dicts: [{"text": str, "type": str}, ...]
        """
        print(f"Extracting text from {self.pdf_path} (Markdown approach)...")
        # Ensure we use extract_text_docling as requested (to keep markdown)
        text = self.pdf_processor.extract_text_docling()
        chunks = self.pdf_processor.split_into_chunks(text)
        
        processed_chunks = []
        print(f"Processing {len(chunks)} chunks with LLM classification...")
        import re
        
        for i, chunk in enumerate(chunks):
            # Extract base64 images
            base64_images = []
            for m in re.finditer(r"!\[.*?\]\(data:image/[^;]+;base64,([^)]+)\)", chunk):
                base64_images.append(m.group(1))
            
            clean_chunk = re.sub(r"!\[.*?\]\(data:image/[^;]+;base64,[^)]+\)", "[Visual Image Extracted]", chunk)

            print(f"Classifying chunk {i+1}/{len(chunks)}... (Found {len(base64_images)} images)")
            result = self.llm.classify_and_summarize_chunk(clean_chunk, base64_images)
            
            chunk_type = result.get("classification", "normal_text")
            processed_text = result.get("processed_text", "")
            
            final_text = processed_text if (processed_text and chunk_type != "normal_text") else clean_chunk
            
            processed_chunks.append({
                "text": final_text,
                "type": chunk_type,
                "original_chunk": clean_chunk
            })
            print(f" -> Type: {chunk_type}")
            
        return processed_chunks
