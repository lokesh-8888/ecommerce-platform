import os
import time
import json
import random
import logging
from datetime import datetime, timezone
from dotenv import load_dotenv
from faker import Faker
from pydantic import BaseModel, Field
from typing import List
from confluent_kafka import Producer

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("order-producer")

# Faker setup
fake = Faker()
Faker.seed(random.randint(1, 10000))

# Pydantic models for order events
class CustomerModel(BaseModel):
    name: str
    email: str
    country: str

class OrderItemModel(BaseModel):
    product_name: str
    category: str
    price: float = Field(gt=0)
    quantity: int = Field(gt=0)

class OrderEventModel(BaseModel):
    customer: CustomerModel
    items: List[OrderItemModel]
    order_date: str
    status: str

# Configurable constants
BROKER_URL = os.getenv("BROKER_URL", "localhost:9092")
ORDER_TOPIC = os.getenv("ORDER_TOPIC", "orders")
INTERVAL = float(os.getenv("PRODUCER_INTERVAL_SECONDS", "2.0"))

# Products definitions matching seed data categories
PRODUCT_TEMPLATES = {
    'Electronics': [
        ('Smartphone X', 999.99), ('Laptop Pro', 1499.50), ('Wireless Earbuds', 149.99), 
        ('Smart Watch', 299.00), ('Bluetooth Speaker', 79.99), ('4K Monitor', 449.99)
    ],
    'Clothing': [
        ('Classic T-Shirt', 24.99), ('Slim Fit Jeans', 59.99), ('Leather Jacket', 199.99), 
        ('Running Shoes', 89.99), ('Wool Sweater', 69.99), ('Summer Dress', 49.99)
    ],
    'Home & Kitchen': [
        ('Coffee Maker', 89.95), ('Air Fryer', 119.99), ('Blender', 49.99), 
        ('Chef Knife Set', 129.99), ('Ceramic Pan', 39.99), ('Vacuum Cleaner', 179.99)
    ],
    'Books': [
        ('Sci-Fi Novel', 14.99), ('History of Art', 39.99), ('Python Programming', 49.99), 
        ('Cooking Masterclass', 29.99), ('Mystery Thriller', 12.99), ('Self-Improvement Guide', 19.99)
    ],
    'Sports': [
        ('Yoga Mat', 29.99), ('Dumbbell Set', 79.99), ('Water Bottle', 19.99), 
        ('Tennis Racket', 119.99), ('Camping Tent', 149.99), ('Backpack', 49.99)
    ]
}

COUNTRIES = ['USA', 'Canada', 'UK', 'Germany', 'France', 'Australia', 'Japan', 'India']

def delivery_report(err, msg):
    """Callback called once message delivered or failed."""
    if err is not None:
        logger.error(f"Message delivery failed: {err}")
    else:
        logger.info(f"Message delivered to {msg.topic()} [{msg.partition()}] at offset {msg.offset()}")

def generate_fake_order() -> OrderEventModel:
    customer = CustomerModel(
        name=fake.name(),
        email=fake.unique.email(),
        country=random.choice(COUNTRIES)
    )
    
    num_items = random.randint(1, 3)
    items = []
    
    categories = list(PRODUCT_TEMPLATES.keys())
    for _ in range(num_items):
        cat = random.choice(categories)
        prod_name, prod_price = random.choice(PRODUCT_TEMPLATES[cat])
        
        # Add random variation to prices (±10%)
        price_var = random.uniform(0.9, 1.1)
        final_price = round(prod_price * price_var, 2)
        
        items.append(
            OrderItemModel(
                product_name=prod_name,
                category=cat,
                price=final_price,
                quantity=random.randint(1, 3)
            )
        )
        
    return OrderEventModel(
        customer=customer,
        items=items,
        order_date=datetime.now(timezone.utc).isoformat(),
        status="pending"
    )

def main():
    logger.info("Starting order producer microservice...")
    logger.info(f"Connecting to Kafka broker at {BROKER_URL}...")
    
    # Initialize Kafka producer
    conf = {
        'bootstrap.servers': BROKER_URL,
        'client.id': 'ecommerce-producer-client'
    }
    
    try:
        producer = Producer(conf)
    except Exception as e:
        logger.error(f"Failed to create producer: {e}")
        return

    logger.info(f"Successfully connected! Streaming events to topic '{ORDER_TOPIC}' every {INTERVAL}s.")
    
    try:
        while True:
            # Generate event
            order_event = generate_fake_order()
            payload = order_event.model_dump_json()
            
            # Publish to topic
            # Use customer email as partition key to keep a customer's orders ordered
            producer.produce(
                topic=ORDER_TOPIC,
                key=order_event.customer.email,
                value=payload.encode('utf-8'),
                callback=delivery_report
            )
            
            # Trigger delivery report callbacks
            producer.poll(0)
            
            time.sleep(INTERVAL)
            
    except KeyboardInterrupt:
        logger.info("Shutting down producer...")
    finally:
        # Flush any remaining messages
        logger.info("Flushing remaining messages...")
        producer.flush(timeout=5.0)
        logger.info("Shutdown complete.")

if __name__ == "__main__":
    main()
