import os
import sys
import time
import json
import uuid
import random
import signal
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv
from faker import Faker
from pydantic import BaseModel, Field
import boto3

# Load environment variables
load_dotenv()

# Structured JSON Logger Setup
class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name
        }
        if record.exc_info:
            log_record["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(log_record)

logger = logging.getLogger("producer")
logger.setLevel(logging.INFO)
log_handler = logging.StreamHandler(sys.stdout)
log_handler.setFormatter(JsonFormatter())
logger.addHandler(log_handler)

# Configuration
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL")
LOCALSTACK_ENDPOINT = os.getenv("LOCALSTACK_ENDPOINT")
HEALTHCHECK_FILE_PATH = os.getenv("HEALTHCHECK_FILE_PATH", "healthcheck.txt")

# Standard Product Prices Lookup matching the database seed
PRODUCT_PRICES = {
    1: 965.56, 2: 958.98, 3: 770.09, 4: 288.91, 5: 732.24,
    6: 291.24, 7: 987.89, 8: 365.56, 9: 126.0, 10: 787.21,
    11: 600.49, 12: 720.33, 13: 753.08, 14: 861.66, 15: 1112.77,
    16: 365.69, 17: 485.0, 18: 1218.02, 19: 827.65, 20: 604.15,
    21: 891.88, 22: 1069.4, 23: 352.45, 24: 413.18, 25: 1150.77,
    26: 348.74, 27: 345.98, 28: 522.81, 29: 644.6, 30: 203.77
}

# Signal Handler Flag
running = True

def handle_shutdown(signum, frame):
    global running
    logger.info(f"Signal {signum} received. Initiating graceful shutdown...")
    running = False

# Register signal handlers for graceful shutdown
signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)

class OrderEvent(BaseModel):
    order_id: str
    customer_id: int = Field(ge=1, le=50)
    product_id: int = Field(ge=1, le=30)
    quantity: int = Field(ge=1, le=5)
    unit_price: float = Field(gt=0)
    timestamp: str
    status: str

def generate_order_event() -> OrderEvent:
    """Generates a randomized, realistic order event matching the Pydantic schema."""
    product_id = random.randint(1, 30)
    unit_price = PRODUCT_PRICES.get(product_id, 19.99)
    
    # Add minor price variance of ±5%
    price_var = random.uniform(0.95, 1.05)
    final_price = round(unit_price * price_var, 2)
    
    # Simulating realistic status distribution:
    # 10% pending, 15% processing, 20% shipped, 50% delivered, 5% cancelled
    statuses = ["pending", "processing", "shipped", "delivered", "cancelled"]
    weights = [10, 15, 20, 50, 5]
    simulated_status = random.choices(statuses, weights=weights, k=1)[0]
    
    return OrderEvent(
        order_id=str(uuid.uuid4()),
        customer_id=random.randint(1, 50),
        product_id=product_id,
        quantity=random.randint(1, 5),
        unit_price=final_price,
        timestamp=datetime.now(timezone.utc).isoformat(),
        status=simulated_status
    )

def write_healthcheck_file():
    """Writes the current timestamp to the health check status file."""
    try:
        with open(HEALTHCHECK_FILE_PATH, "w") as f:
            f.write(datetime.now(timezone.utc).isoformat())
    except Exception as e:
        logger.error(f"Failed to write health check file: {e}")

def get_sqs_client():
    """Initializes the SQS client, pointing to LocalStack if specified."""
    if LOCALSTACK_ENDPOINT:
        logger.info(f"Connecting to SQS via LocalStack at {LOCALSTACK_ENDPOINT}")
        return boto3.client(
            "sqs",
            endpoint_url=LOCALSTACK_ENDPOINT,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "mock_key"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "mock_secret"),
            region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )
    else:
        logger.info("Connecting to SQS on real AWS infrastructure")
        return boto3.client("sqs")

def main():
    logger.info("Starting SQS order producer microservice...")
    
    if not SQS_QUEUE_URL:
        logger.error("SQS_QUEUE_URL environment variable is not defined. Exiting.")
        sys.exit(1)
        
    try:
        sqs = get_sqs_client()
        # Auto-create queues if running locally on LocalStack
        if LOCALSTACK_ENDPOINT:
            try:
                logger.info("LocalStack environment detected. Auto-creating 'orders' SQS queue...")
                sqs.create_queue(QueueName="orders")
            except Exception as q_err:
                logger.warning(f"Could not auto-create SQS queue in LocalStack: {q_err}")
    except Exception as e:
        logger.error(f"Failed to initialize SQS client: {e}")
        sys.exit(1)
        
    logger.info(f"Producing order events to SQS Queue: {SQS_QUEUE_URL}")
    
    while running:
        try:
            # Generate event
            event = generate_order_event()
            payload = event.model_dump_json()
            
            # Send message to AWS SQS
            sqs.send_message(
                QueueUrl=SQS_QUEUE_URL,
                MessageBody=payload
            )
            
            logger.info(f"Successfully sent event {event.order_id} to SQS")
            
            # Update liveness check file
            write_healthcheck_file()
            
        except Exception as e:
            logger.error(f"Error producing or sending event: {e}")
            
        # Randomized interval between 2 and 5 seconds
        sleep_time = random.uniform(2.0, 5.0)
        
        # Sleep in small increments to respond quickly to shutdown signals
        elapsed = 0.0
        while running and elapsed < sleep_time:
            time.sleep(0.2)
            elapsed += 0.2
            
    logger.info("Graceful shutdown completed successfully. Exiting.")

if __name__ == "__main__":
    main()
