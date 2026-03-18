import re
from v1.config import FILE_PATH
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.datamodel.base_models import InputFormat
try:
    from docling_core.types.doc import ImageRefMode
except ImportError:
    pass # fallback

class PdfProcessor:
    def __init__(self, pdf_path: str) -> None:
        self.pdf_path = pdf_path
        pipeline_options = PdfPipelineOptions()
        pipeline_options.generate_picture_images = True
        self.converter = DocumentConverter(
            allowed_formats=[InputFormat.PDF],
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
            }
        )

    # def extract_text(self):
    #     reader = PdfReader(self.pdf_path)
    #     text = ""
    #     for page in reader.pages:
    #         page_text = page.extract_text()
    #         if page_text:
    #             text += page_text + "\n"
    #     return text
        

    def extract_text_docling(self):
        result = self.converter.convert(self.pdf_path)
        try:
            return result.document.export_to_markdown(image_mode=ImageRefMode.EMBEDDED)
        except NameError:
            # If ImageRefMode import failed
            return result.document.export_to_markdown()

    def _clean_text(self, text: str) -> str:
        """Remove excess whitespace while preserving paragraph breaks."""
        # Collapse multiple spaces into one
        text = re.sub(r"[ \t]+", " ", text)
        # Collapse 3+ newlines into 2 (preserve paragraph breaks)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def split_into_chunks(
        self,
        text: str,
        chunk_size: int = 500,
        chunk_overlap: int = 80,
    ) -> list[str]:
        """
        Sentence-aware chunking strategy using LangChain.

        This method:
        1. Cleans up messy PDF whitespace.
        2. Splits the text logically using LangChain's RecursiveCharacterTextSplitter.
        3. Keeps the last few sentences as overlap for the next chunk so that
           context is never lost between chunks.
        """
        text = self._clean_text(text)
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""]
        )
        
        return text_splitter.split_text(text)


if __name__ == "__main__":
    pdf_processor = PdfProcessor(FILE_PATH)
    text = pdf_processor.extract_text_docling()
    chunks = pdf_processor.split_into_chunks(text)
    print(f"Total chunks: {len(chunks)}\n")
    for i, chunk in enumerate(chunks[:5], start=1):
        print(f"--- Chunk {i} (length: {len(chunk)}) ---")
        print(chunk[:200])
        print("...\n")
