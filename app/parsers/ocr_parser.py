# import pytesseract
# from PIL  import Image

# class OcrImage:

#     def __init__(self, img_path):
#         self.img_path = img_path

    
#     def process(self):
#         img = Image.open(self.img_path)
#         img = img.convert("RGB")
#         text = pytesseract.image_to_string(img)
#         print(repr(text))
#         print(text)

#         return text
    

# if __name__ == "__main__":
#     o1=OcrImage("data/pdfs/img/ocr-test.webp")
#     o1.process()


from docling.document_converter import DocumentConverter

source = "https://arxiv.org/pdf/2408.09869"
converter = DocumentConverter()
doc = converter.convert(source).document
print(doc.export_to_markdown())