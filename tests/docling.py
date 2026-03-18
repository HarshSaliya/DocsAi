from docling.document_converter import DocumentConverter

source = "/home/harsh-saliya/python/persnoal_ai/data/pdfs/llm_test_document_v2.pdf" #here add pdfs
converter = DocumentConverter()
doc = converter.convert(source).document
print(doc.export_to_markdown())