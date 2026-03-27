import pandas as pd
from pathlib import Path


class ExcelParser:
    file_type = "excel"

    def __init__(self, file_path: str, metadata_cols: list | None = None):
        self.file_path = file_path
        self.file_type = "csv" if self.file_path.endswith("csv") else "excel"
        self.metadata_cols = metadata_cols or []
        print("EXCEL File is calling.....................e")

    def detect_metadata_columns(self, df: pd.DataFrame) -> list:
        """
        Smart heuristic to automatically identify columns suitable for Vector DB filtering.
        Looks for low-cardinality categorical data, dates, and booleans, avoiding large text blobs.
        """
        detected = []
        total_rows = len(df)
        
        if total_rows == 0:
            return list(df.columns)
            
        for col in df.columns:
            dtype = df[col].dtype
            
            # Dates, Booleans, and Numerics are excellent for precise filtering/ranges
            if pd.api.types.is_bool_dtype(dtype) or pd.api.types.is_datetime64_any_dtype(dtype) or pd.api.types.is_numeric_dtype(dtype):
                detected.append(col)
                continue
                
            num_unique = df[col].nunique()
            unique_ratio = num_unique / total_rows if total_rows > 0 else 0
            
            # Text evaluation: Categories or Short Identifiers
            sample = df[col].dropna().astype(str).head(100)
            if len(sample) > 0:
                avg_len = sample.str.len().mean()
                
                # Good text metadata:
                # 1. Categories (low unique_ratio, e.g. status) and reasonably short
                is_category = (unique_ratio <= 0.3 or num_unique < 20) and avg_len < 50
                
                # 2. Key/Identifier columns (short strings like "INV-1002")
                is_short_id = avg_len < 30
                
                if is_category or is_short_id:
                    detected.append(col)

        return detected

    def _read_all_sheets(self) -> dict:
        path = Path(self.file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

        if self.file_path.endswith(".csv"):
            return {"default": pd.read_csv(self.file_path)}

        return pd.read_excel(self.file_path, sheet_name=None)

    def get_adaptive_batch_size(self, total_rows: int) -> int:
        """Dynamically decides how many rows to group into one vector chunk."""
        if total_rows < 1000:
            return 1
        if total_rows < 10000:
            return 10
        if total_rows < 50000:
            return 20
        return 30  # Grouping 30 rows for very large files (100k+)

    def split_excel(self) -> list[dict]:
        sheets = self._read_all_sheets()
        docs = []

        file_name = Path(self.file_path).name

        for sheet_name, df in sheets.items():
            df = df.dropna(how="all").fillna("")
            total_rows = len(df)
            total_cols = len(df.columns)
            
            print(f"Processing Sheet: {sheet_name} | Rows: {total_rows} | Columns: {total_cols}")
            
            rows_per_chunk = self.get_adaptive_batch_size(total_rows)
            smart_metadata_cols = self.detect_metadata_columns(df)
            final_metadata_cols = set(list(smart_metadata_cols) + self.metadata_cols)

            all_rows = df.to_dict(orient="records")
            
            for i in range(0, total_rows, rows_per_chunk):
                batch_rows = all_rows[i : i + rows_per_chunk]
                
                batch_texts = []
                # Record range for metadata
                start_row = i + 2
                end_row = i + len(batch_rows) + 1
                
                # We take metadata from the FIRST row of the batch as a representative
                # In most CSVs, metadata like "Category" or "Status" stays stable in a local group
                representative_row = batch_rows[0]
                
                for idx, row in enumerate(batch_rows):
                    row_items = [f"Row {start_row + idx}:"]
                    for col, val in row.items():
                        val_str = str(val).strip()
                        if val_str:
                            row_items.append(f"{col}: {val_str}")
                    batch_texts.append(" ".join(row_items))
                
                combined_text = "\n".join(batch_texts)
                
                # Base structural metadata
                metadata = {
                    "source": file_name,
                    "sheet_name": sheet_name,
                    "row_range": f"{start_row}-{end_row}"
                }
                
                # Assign detected filterable data from representative row
                for m_col in final_metadata_cols:
                    if m_col in representative_row:
                        val = representative_row[m_col]
                        if pd.notna(val) and str(val).strip() != "":
                            metadata[m_col.lower()] = val

                if combined_text:
                    docs.append({
                        "text": f"[File: {file_name} | Sheet: {sheet_name} | Rows: {start_row}-{end_row}]\n{combined_text}",
                        "metadata": metadata
                    })

        return docs

    def to_chunks(self) -> list[dict]:
        return self.split_excel()


if __name__ == "__main__":
    from app.core.config import FILE_PATH
    excel1 = ExcelParser(file_path=FILE_PATH)
    print(excel1.to_chunks())
