from pypdf import PdfReader

source = "/home/harsh-saliya/python/persnoal_ai/data/pdfs/llm_test_document_v2.pdf"

reader = PdfReader(source)
print(f"Total pages: {len(reader.pages)}")

full_text = ""
for page in reader.pages:
    full_text += page.extract_text() + "\n"

print(full_text)