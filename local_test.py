row = {
    "Team 1": "Pakistan",
    "Team 2": "England",
    "Winner": "England",
    "Year": 1978,
    "Margin": 12,
    "Notes": ""
}


class ColumnClassifier:

    def classify(self, row):
        text_cols = []
        numeric_cols = []

        for key, val in row.items():
            # print(key)
            # print(val)
            if isinstance(val, (int, float)):
                numeric_cols.append(key)
            else:
                text_cols.append(key)
        # print("here is text", text_cols)
        # print("here is text", numeric_cols)

        return text_cols, numeric_cols


class MetadataBuilder:

    def __init__(self):
        self.columclass = ColumnClassifier()
        self.metadata = {}


    def build(self, row):
        text_cols, numeric_cols = self.columclass.classify(row=row)
        # print("DEBUG build ::::: here is text", text_cols)
        # print("*********", row)

        for i in range(len(text_cols[:3])):
            self.metadata[text_cols[i]] = row.get(text_cols[i])

        for j in range(len(numeric_cols[:2])):
            self.metadata[numeric_cols[j]] = row.get(numeric_cols[j])

        return self.metadata

class DocumentBuilder:
    def __init__(self):
        self.classifier = ColumnClassifier()
        self.metadata_builder = MetadataBuilder()
        self.sheet = "default"

    def build_text(self, row):
        return " ".join(f"{k}:{v}" for k, v in row.items())

    def build_document(self, row, sheet_name, row_number):
        text = self.build_text(row=row)
        metadata = self.metadata_builder.build(row=row)
        metadata["sheet_name"] = sheet_name
        metadata["row_number"] = row_number
        dic ={"text":text,"metadata": metadata}
        return dic

c1= ColumnClassifier()
meta = MetadataBuilder()
# print(meta.build(row=row))

d1=DocumentBuilder()
# print(d1.build_text(row=row))
print(d1.build_document(row=row, sheet_name="default", row_number=4))