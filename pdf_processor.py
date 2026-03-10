import re
from config import FILE_PATH
from pypdf import PdfReader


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
        """Remove excess whitespace while preserving paragraph breaks."""
        # Collapse multiple spaces into one
        text = re.sub(r"[ \t]+", " ", text)
        # Collapse 3+ newlines into 2 (preserve paragraph breaks)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _split_into_sentences(self, text: str) -> list[str]:
        """Split text into sentences using common boundary patterns."""
        # Split on period/question mark/exclamation followed by space or newline,
        # OR split on double newlines (paragraph breaks)
        sentences = re.split(r"(?<=[.?!])\s+|\n\n", text)
        return [s.strip() for s in sentences if s.strip()]

    def split_into_chunks(
        self,
        text: str,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> list[str]:
        """
        Sentence-aware chunking strategy.

        Instead of blindly slicing every N characters (which cuts words and
        sentences in half), this method:
        1. Cleans up messy PDF whitespace.
        2. Splits the text into individual sentences.
        3. Groups sentences together until the chunk reaches ~chunk_size chars.
        4. Keeps the last few sentences as overlap for the next chunk so that
           context is never lost between chunks.
        """
        text = self._clean_text(text)
        sentences = self._split_into_sentences(text)

        chunks: list[str] = []
        current_chunk: list[str] = []
        current_length: int = 0

        for sentence in sentences:
            # If adding this sentence would exceed chunk_size and we already
            # have content, finalize the current chunk first.
            if current_length + len(sentence) > chunk_size and current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append(chunk_text)

                # Keep the last few sentences as overlap for the next chunk
                overlap_chunk: list[str] = []
                overlap_length: int = 0
                for s in reversed(current_chunk):
                    if overlap_length + len(s) > chunk_overlap:
                        break
                    overlap_chunk.insert(0, s)
                    overlap_length += len(s)

                current_chunk = overlap_chunk
                current_length = overlap_length

            current_chunk.append(sentence)
            current_length += len(sentence)

        # Don't forget the last chunk
        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks


if __name__ == "__main__":
    pdf_processor = PdfProcessor(FILE_PATH)
    text = pdf_processor.extract_text()
    chunks = pdf_processor.split_into_chunks(text)
    print(f"Total chunks: {len(chunks)}\n")
    for i, chunk in enumerate(chunks[:5], start=1):
        print(f"--- Chunk {i} (length: {len(chunk)}) ---")
        print(chunk[:200])
        print("...\n")
