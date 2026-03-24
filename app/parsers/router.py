from app.parsers.pdf_parser import PdfProcessor
from app.parsers.xlsx_parser import ExcelParser
from app.core.logger import get_logger
from app.core.config import FILE_PATH

logger = get_logger(__name__)

EXCEL_EXTENSIONS: tuple[str, ...] = (".xlsx", ".xlsm", ".xls", ".csv", ".xlsb")


class FileRouter:
    """Routes a file to the correct parser based on its extension."""

    def __init__(self, file_path: str) -> None:
        self.file_path = file_path

    def get_parser(self):
        if self.file_path.endswith(".pdf"):
            logger.info("File type detected: PDF")
            return PdfProcessor(self.file_path)

        elif self.file_path.endswith(EXCEL_EXTENSIONS):
            logger.info("File type detected: Excel/CSV")
            return ExcelParser(self.file_path)

        else:
            raise ValueError(
                f"Unsupported file type for path: '{self.file_path}'. "
                f"Supported types: .pdf, {', '.join(EXCEL_EXTENSIONS)}"
            )


if __name__ == "__main__":
    router = FileRouter(file_path=FILE_PATH)
    parser = router.get_parser()
    print(f"Parser selected: {type(parser).__name__}")