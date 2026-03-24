import pandas as pd
from pathlib import Path
from app.core.config import FILE_PATH


class ExcelParser:
    file_type = "excel"

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_type = "csv" if self.file_path.endswith("csv") else "excel"
        print("EXCEL File is calling.....................e")
    
    
    def _read_all_sheets(self) -> dict:
        path = Path(self.file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        if self.file_path.endswith(".csv"):
            return {"default": pd.read_csv(self.file_path)}

        return pd.read_excel(self.file_path, sheet_name=None)

    def split_excel(self) -> list[str]:
        sheets = self._read_all_sheets()
        docs = []

        for sheet_name, df in sheets.items():
            df = df.dropna(how="all").fillna("")

            columns = list(df.columns)[:20]  # limit

            for row in df.to_dict(orient="records"):
                text = ", ".join(
                    f"{col}: {row[col]}"
                    for col in columns
                    if str(row[col]).strip() != ""
                )

                if text:
                    docs.append(f"[Sheet: {sheet_name}] {text}")

        return docs

    def to_chunks(self) -> list[str]:
        return self.split_excel()


if __name__ == "__main__":
    excel1 = ExcelParser(file_path=FILE_PATH)
    print(excel1.to_chunks())

