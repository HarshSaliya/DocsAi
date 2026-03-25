from app.parsers.xlsx_parser import ExcelParser
from app.core.config import FILE_PATH
import pandas as pd
from pathlib import Path

path = Path(FILE_PATH)
df = pd.read_csv(path) if path.suffix == '.csv' else pd.read_excel(path)

# Simulate OLD code that user ran:
df = df.dropna(how="all").fillna("")
columns = list(df.columns)[:20]

parser = ExcelParser(file_path=FILE_PATH)
text_cols, numeric_cols = parser.classify_columns(df)

docs_old = []
for row in df.to_dict(orient="records"):
    text = ", ".join(
        f"{col}: {row[col]}"
        for col in columns
        if str(row[col]).strip() != ""
    )
    metadata = parser.build_metadata(row, text_cols, numeric_cols)
    if text:
        docs_old.append(f"[Sheet: default] {text} {metadata}")

print(f"Total old chunks: {len(docs_old)}")

