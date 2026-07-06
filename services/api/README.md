# API Service

The API service exposes REST endpoints built with FastAPI, allowing developers and dashboard clients to query order stats, metrics, and histories stored in PostgreSQL.

## Responsibilities

- Query transactional/aggregated order data from PostgreSQL.
- Expose endpoints for metrics (e.g. total revenue, average order value, order volume).
- Serve order list & detail views.
- Provide health-check endpoints.

## Technical Details

- Python 3.11
- FastAPI, Uvicorn, SQLAlchemy, psycopg2-binary, Pydantic, Python-dotenv.
