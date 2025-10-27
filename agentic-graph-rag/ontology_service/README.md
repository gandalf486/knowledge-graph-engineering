# Ontology Service

## Human-in-the-Loop Review and Audit Log

This service supports a review queue for human-in-the-loop approval of ontology changes, and a persistent audit log for all review actions.

- Review endpoints: `/review/submit`, `/review/queue`, `/review/approve`, `/review/reject`
- Audit log endpoint: `/audit/log`

Review queue and audit log are stored in `review_queue.json` and `audit_log.json` in the service directory.

## Usage
- Submit a node/edge for review: `POST /review/submit`
- Approve/reject with reviewer and comments: `POST /review/approve` or `POST /review/reject`
- Fetch audit log: `GET /audit/log`

See `review_queue.py` for details.
