# Ingestion Service

## PII Redaction and Provenance Logging

This service uses Presidio to redact PII from all ingested text chunks and logs provenance for each chunk in `provenance.log`.

- PII redaction: see `pii_redaction.py` (requires `presidio-analyzer` and `presidio-anonymizer`)
- Provenance log: `provenance.log` (JSON lines: file_id, chunk_index, timestamp, hashes)

Install dependencies:
```
pip install presidio-analyzer presidio-anonymizer
```

Provenance logging is extensible to a database or ledger for production.
