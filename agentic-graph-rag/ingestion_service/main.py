from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
import logging

from infra.logging_config import configure_json_logging
import pdfplumber

import os
import json
from datetime import datetime

from chunking import chunk_text
from storage import init_db, save_file, save_chunk, get_chunks
from structured_extraction import extract_tables_from_pdf, save_tables
from infra.config import settings
from mq_utils import publish_to_ingestion_queue
from pii_redaction import redact_pii


configure_json_logging()
app = FastAPI()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
init_db()



# Use message queue for pipeline communication
def log_provenance(file_id, chunk_index, redacted_text, original_text):
    # Simple provenance log to file (could be DB or ledger)
    with open("provenance.log", "a") as f:
        f.write(json.dumps({
            "file_id": file_id,
            "chunk_index": chunk_index,
            "timestamp": datetime.utcnow().isoformat(),
            "redacted_text_hash": hash(redacted_text),
            "original_text_hash": hash(original_text)
        }) + "\n")

def forward_chunks_to_entity_extraction(file_id, chunks):
    for idx, chunk in enumerate(chunks):
        redacted = redact_pii(chunk)
        log_provenance(file_id, idx, redacted, chunk)
        message = {
            "file_id": file_id,
            "chunk_index": idx,
            "text": redacted
        }
        try:
            publish_to_ingestion_queue(message)
        except Exception as e:
            print(f"Failed to enqueue chunk {idx} for file {file_id}: {e}")

@app.post("/upload")
async def upload_document(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    try:
        # Sanitize filename
        safe_filename = os.path.basename(file.filename)
        if not safe_filename.lower().endswith('.pdf'):
            logging.warning(f"Rejected upload: unsupported file type {safe_filename}")
            raise HTTPException(status_code=400, detail="Unsupported file type")
        file_path = os.path.join(UPLOAD_DIR, safe_filename)
        with open(file_path, "wb") as f:
            f.write(await file.read())
        text = ""
        tables = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text += page.extract_text() or ""
            # Extract tables as structured data
            tables = extract_tables_from_pdf(file_path)
        except Exception as e:
            logging.error(f"PDF extraction failed for {safe_filename}: {e}")
            raise HTTPException(status_code=400, detail="PDF extraction failed")
        file_id = save_file(safe_filename, file_path)
        chunks = chunk_text(text)
        for idx, chunk in enumerate(chunks):
            save_chunk(file_id, idx, chunk)
        # Save tables as JSON, link to file_id
        table_paths = save_tables(tables, file_id) if tables else []
        logging.info(f"Uploaded file {safe_filename} as file_id {file_id} with {len(chunks)} chunks and {len(table_paths)} tables")
        # Pipeline automation: forward chunks to entity extraction in background
        background_tasks.add_task(forward_chunks_to_entity_extraction, file_id, chunks)
        return {
            "file_id": file_id,
            "filename": safe_filename,
            "num_chunks": len(chunks),
            "num_tables": len(table_paths),
            "table_files": table_paths
        }
    except Exception as e:
        logging.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/chunks/{file_id}")
def fetch_chunks(file_id: int):
    try:
        chunk_list = get_chunks(file_id)
        return {"file_id": file_id, "chunks": [{"index": idx, "text": text} for idx, text in chunk_list]}
    except Exception as e:
        logging.error(f"Chunk fetch failed for file_id {file_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Health check endpoint for monitoring
@app.get("/health")
def health():
    return {"status": "ok"}
