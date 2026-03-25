import pandas as pd
from pathlib import Path
from app.core.config import FILE_PATH


class ExcelParser:
    file_type = "excel"

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.file_type = "csv" if self.file_path.endswith("csv") else "excel"
        print("EXCEL File is calling.....................e")

    
    def classify_columns(self, df):
        text_cols = []
        numeric_cols = []

        for col in df.columns:
            if pd.api.types.is_numeric_dtype(df[col]):
                numeric_cols.append(col)
            else:
                text_cols.append(col)

        return text_cols, numeric_cols
    
    def build_metadata(self, row, text_cols, numeric_cols):
        metadata = {}

        # keep small important text fields
        for col in text_cols[:3]:
            val = row[col]
            if pd.notna(val):
                metadata[col.lower()] = val

        # keep numeric fields (important for filtering)
        for col in numeric_cols[:5]:
            val = row[col]
            if pd.notna(val):
                metadata[col.lower()] = val

        return metadata
    
    
    def _read_all_sheets(self) -> dict:
        path = Path(self.file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        if self.file_path.endswith(".csv"):
            return {"default": pd.read_csv(self.file_path)}

        return pd.read_excel(self.file_path, sheet_name=None)

    def split_excel(self) -> list[dict]:
        sheets = self._read_all_sheets()
        docs = []

        for sheet_name, df in sheets.items():
            df = df.dropna(how="all").fillna("")

            columns = list(df.columns)[:20]  # limit
            text_cols, numeric_cols = self.classify_columns(df)


            for row in df.to_dict(orient="records"):
                text = ", ".join(
                    f"{col}: {row[col]}"
                    for col in columns
                    if str(row[col]).strip() != ""
                )
                metadata = self.build_metadata(row, text_cols, numeric_cols)
                if text:
                    docs.append({
                        "text": f"[Sheet: {sheet_name}] {text}",
                        "metadata": metadata
                    })

        return docs

    def to_chunks(self) -> list[dict]:
        return self.split_excel()


if __name__ == "__main__":
    excel1 = ExcelParser(file_path=FILE_PATH)
    print(excel1.to_chunks())

