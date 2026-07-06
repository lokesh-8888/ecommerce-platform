# Producer Service

The Producer service is responsible for generating simulated/fake order stream data and publishing it to a Kafka message broker.

## Responsibilities

- Generate realistic order data including order items, customers, prices, and timestamps.
- Validate data structure using Pydantic.
- Stream data into the Kafka topic at a configurable interval.

## Technical Details

- Python 3.11
- Libraries: `confluent-kafka` or `kafka-python`, `faker`, `pydantic`, `python-dotenv`.
