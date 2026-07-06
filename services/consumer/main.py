import os
import sys
import json
import logging
import asyncio
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, Response, status
from pydantic import BaseModel, Field
import boto3
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, select, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

# Load environment variables
load_dotenv()

# JSON structured logging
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

logger = logging.getLogger("consumer")
logger.setLevel(logging.INFO)
log_handler = logging.StreamHandler(sys.stdout)
log_handler.setFormatter(JsonFormatter())
logger.addHandler(log_handler)

# Configuration
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL")
DLQ_QUEUE_URL = os.getenv("DLQ_QUEUE_URL")
LOCALSTACK_ENDPOINT = os.getenv("LOCALSTACK_ENDPOINT")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ecommerce")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres_password")

DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# SQLAlchemy Async Setup
Base = declarative_base()
engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

# Prometheus Metrics
MESSAGES_PROCESSED = Counter("messages_processed_total", "Total SQS messages successfully processed and written to database")
MESSAGES_FAILED = Counter("messages_failed_total", "Total SQS messages that failed processing")
QUEUE_DEPTH = Gauge("queue_depth", "Approximate number of visible messages in the SQS queue")

# Global flags
running = True
worker_task = None

# SQS Client helper
def get_sqs_client():
    if LOCALSTACK_ENDPOINT:
        return boto3.client(
            "sqs",
            endpoint_url=LOCALSTACK_ENDPOINT,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "mock_key"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "mock_secret"),
            region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )
    return boto3.client("sqs")

sqs_client = get_sqs_client()

# SQLAlchemy Models
class Customer(Base):
    __tablename__ = 'customers'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    signup_date = Column(DateTime(timezone=True))
    country = Column(String(50), nullable=False)

class Product(Base):
    __tablename__ = 'products'
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    stock_quantity = Column(Integer, nullable=False)

class Order(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=False)
    order_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(20), nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)

class OrderItem(Base):
    __tablename__ = 'order_items'
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)

# Pydantic schema validation
class OrderEvent(BaseModel):
    order_id: str
    customer_id: int = Field(ge=1, le=50)
    product_id: int = Field(ge=1, le=30)
    quantity: int = Field(ge=1, le=5)
    unit_price: float = Field(gt=0)
    timestamp: str
    status: str

# Async DB writes helper
async def save_order_to_db(db: AsyncSession, event: OrderEvent):
    # 1. Resolve Customer (create placeholder if needed)
    customer_stmt = select(Customer).where(Customer.id == event.customer_id)
    customer = (await db.execute(customer_stmt)).scalar_one_or_none()
    
    if not customer:
        logger.info(f"Customer {event.customer_id} not found. Creating placeholder.")
        customer = Customer(
            id=event.customer_id,
            name=f"Customer #{event.customer_id}",
            email=f"customer_{event.customer_id}@example.com",
            signup_date=datetime.now(timezone.utc),
            country="Unknown"
        )
        db.add(customer)
        await db.flush()

    # 2. Resolve Product (create placeholder if needed)
    product_stmt = select(Product).where(Product.id == event.product_id)
    product = (await db.execute(product_stmt)).scalar_one_or_none()
    
    if not product:
        logger.info(f"Product {event.product_id} not found. Creating placeholder.")
        product = Product(
            id=event.product_id,
            name=f"Product #{event.product_id}",
            category="Uncategorized",
            price=event.unit_price,
            stock_quantity=100
        )
        db.add(product)
        await db.flush()

    # 3. Calculate Total amount & insert Order
    total_amount = round(event.quantity * event.unit_price, 2)
    order_date_parsed = datetime.fromisoformat(event.timestamp)
    
    # Check if order already exists to avoid collisions (idempotency)
    order_stmt = select(Order).where(Order.id == int(event.order_id) if event.order_id.isdigit() else False)
    existing_order = (await db.execute(order_stmt)).scalar_one_or_none() if event.order_id.isdigit() else None
    
    if existing_order:
        logger.warning(f"Order {event.order_id} already exists. Skipping insertion.")
        return

    # If order_id is a UUID string, we let PostgreSQL generate order serial id 
    # unless we can parse/use it. We will insert new order.
    # Note: to allow UUIDs, we can either store order_id as String in schema or ignore serial.
    # Our schema.sql uses SERIAL PRIMARY KEY.
    # Therefore, we let SERIAL run and map order_id.
    new_order = Order(
        customer_id=event.customer_id,
        order_date=order_date_parsed,
        status=event.status,
        total_amount=total_amount
    )
    db.add(new_order)
    await db.flush() # Populate new_order.id

    # 4. Insert OrderItem
    new_item = OrderItem(
        order_id=new_order.id,
        product_id=event.product_id,
        quantity=event.quantity,
        unit_price=event.unit_price
    )
    db.add(new_item)
    await db.commit()

# DLQ handling
def send_to_dlq(body: str, error_msg: str):
    if not DLQ_QUEUE_URL:
        logger.error("DLQ_QUEUE_URL not defined. Cannot send message to DLQ.")
        return
        
    try:
        sqs_client.send_message(
            QueueUrl=DLQ_QUEUE_URL,
            MessageBody=body,
            MessageAttributes={
                'ErrorMessage': {
                    'DataType': 'String',
                    'StringValue': error_msg
                }
            }
        )
        logger.info("Successfully pushed invalid message to DLQ")
    except Exception as e:
        logger.error(f"Failed to push message to DLQ: {e}")

# SQS Polling sync handler run inside thread executor
def poll_sqs_sync():
    try:
        response = sqs_client.receive_message(
            QueueUrl=SQS_QUEUE_URL,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=10
        )
        return response.get("Messages", [])
    except Exception as e:
        logger.error(f"SQS ReceiveMessage failed: {e}")
        return []

# SQS Delete sync handler
def delete_sqs_message_sync(receipt_handle: str):
    try:
        sqs_client.delete_message(
            QueueUrl=SQS_QUEUE_URL,
            ReceiptHandle=receipt_handle
        )
    except Exception as e:
        logger.error(f"Failed to delete message from SQS: {e}")

# SQS Queue Depth lookup
def get_queue_depth_sync() -> int:
    try:
        response = sqs_client.get_queue_attributes(
            QueueUrl=SQS_QUEUE_URL,
            AttributeNames=['ApproximateNumberOfMessages']
        )
        return int(response['Attributes']['ApproximateNumberOfMessages'])
    except Exception as e:
        logger.error(f"Failed to retrieve SQS queue depth: {e}")
        return 0

# Core ingestion background worker
async def sqs_ingestion_worker():
    logger.info("SQS Ingestion background worker started")
    
    if LOCALSTACK_ENDPOINT:
        try:
            logger.info("LocalStack detected in consumer. Auto-creating 'orders' and 'orders-dlq' queues...")
            sqs_client.create_queue(QueueName="orders")
            sqs_client.create_queue(QueueName="orders-dlq")
        except Exception as e:
            logger.warning(f"Consumer failed to auto-create SQS queues in LocalStack: {e}")
            
    if not SQS_QUEUE_URL:
        logger.error("SQS_QUEUE_URL not defined. Worker stopping.")
        return
        
    while running:
        messages = await asyncio.to_thread(poll_sqs_sync)
        
        for msg in messages:
            body = msg.get("Body", "")
            receipt_handle = msg.get("ReceiptHandle")
            
            try:
                # 1. Parse and validate
                data = json.loads(body)
                event = OrderEvent(**data)
                
                # 2. Write to PostgreSQL using SQLAlchemy async session
                async with SessionLocal() as db:
                    await save_order_to_db(db, event)
                
                # 3. Delete message from SQS only after DB success
                await asyncio.to_thread(delete_sqs_message_sync, receipt_handle)
                MESSAGES_PROCESSED.inc()
                
            except Exception as e:
                logger.error(f"Error processing SQS message: {str(e)}")
                MESSAGES_FAILED.inc()
                
                # Forward validation/processing errors to DLQ
                send_to_dlq(body, str(e))
                
                # Delete the failed message from primary SQS queue to avoid infinite retries
                await asyncio.to_thread(delete_sqs_message_sync, receipt_handle)

        # Yield control briefly to avoid tight polling loop issues
        await asyncio.sleep(0.1)

# Lifespan manager for background worker
@asynccontextmanager
async def lifespan(app: FastAPI):
    global worker_task, running
    running = True
    worker_task = asyncio.create_task(sqs_ingestion_worker())
    yield
    running = False
    if worker_task:
        logger.info("Stopping SQS Ingestion worker...")
        await worker_task
        logger.info("Worker stopped.")

app = FastAPI(title="SQS Order Consumer", lifespan=lifespan)

# --- FastAPI HTTP Endpoints ---

@app.get("/healthz", status_code=status.HTTP_200_OK)
def health_check():
    """Simple check for container runtime liveness."""
    return {"status": "healthy"}

@app.get("/readyz")
async def ready_check():
    """Confirms both SQS queue and Postgres DB are accessible."""
    # Check Postgres
    try:
        async with SessionLocal() as db:
            await db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Database readiness check failed: {e}")
        return Response(
            content=json.dumps({"status": "unready", "detail": "Postgres is unreachable"}),
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )
        
    # Check SQS
    try:
        # Quick, inexpensive SQS operation
        await asyncio.to_thread(get_queue_depth_sync)
    except Exception as e:
        logger.error(f"SQS readiness check failed: {e}")
        return Response(
            content=json.dumps({"status": "unready", "detail": "SQS is unreachable"}),
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            media_type="application/json"
        )
        
    return {"status": "ready"}

@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint reporting totals and queue depth."""
    try:
        depth = await asyncio.to_thread(get_queue_depth_sync)
        QUEUE_DEPTH.set(depth)
    except Exception:
        pass
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
