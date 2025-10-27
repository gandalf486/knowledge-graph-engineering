import pdfplumber
import pandas as pd
import os
import json

def extract_tables_from_pdf(pdf_path):
    tables = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages):
            for table in page.extract_tables():
                df = pd.DataFrame(table[1:], columns=table[0])
                tables.append({
                    "page": page_num + 1,
                    "table": df.to_dict(orient="records")
                })
    return tables

def save_tables(tables, file_id, output_dir="tables"):
    os.makedirs(output_dir, exist_ok=True)
    table_paths = []
    for idx, table in enumerate(tables):
        table_path = os.path.join(output_dir, f"file{file_id}_table{idx+1}.json")
        with open(table_path, "w") as f:
            json.dump(table, f)
        table_paths.append(table_path)
    return table_paths
