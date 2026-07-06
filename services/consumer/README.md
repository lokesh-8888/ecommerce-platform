# Consumer Service

The Consumer service is responsible for ingesting order events from Kafka, performing processing/enrichment, and storing the records in a PostgreSQL database.

## Responsibilities

- Consume order messages from a Kafka topic.
- Parse and validate order payloads with Pydantic.
- Store order details, order items, and user logs in PostgreSQL database.
- Handle database connection pooling and reconnections.

## Technical Details

- Python 3.11
- Libraries: `confluent-kafka` or `kafka-python`, `sqlalchemy`, `psycopg2-binary`, `pydantic`, `python-dotenv`.
