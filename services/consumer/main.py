import os
import json
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from pydantic import BaseModel, Field
from typing import List
from confluent_kafka import Consumer, KafkaError

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("order-consumer")

# Configuration
BROKER_URL = os.getenv("BROKER_URL", "localhost:9092")
ORDER_TOPIC = os.getenv("ORDER_TOPIC", "orders")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ecommerce")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres_password")

# PostgreSQL Connection String
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# SQLAlchemy Setup
Base = declarative_base()
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)

# SQLAlchemy DB Models
class Customer(Base):
    __tablename__ = 'customers'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, unique=True)
    signup_date = Column(DateTime(timezone=True))
    country = Column(String(50), nullable=False)
    orders = relationship("Order", back_populates="customer")

class Product(Base):
    __tablename__ = 'products'
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    stock_quantity = Column(Integer, nullable=False)
    items = relationship("OrderItem", back_populates="product")

class Order(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=False)
    order_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(20), nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    
    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

class OrderItem(Base):
    __tablename__ = 'order_items'
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="items")

# Pydantic Schemas for incoming Event validation
class CustomerEvent(BaseModel):
    name: str
    email: str
    country: str

class OrderItemEvent(BaseModel):
    product_name: str
    category: str
    price: float
    quantity: int

class OrderEvent(BaseModel):
    customer: CustomerEvent
    items: List[OrderItemEvent]
    order_date: str
    status: str

def process_order_event(db_session, event: OrderEvent):
    """Processes order event, creating customer/product if they don't exist."""
    # 1. Resolve or Create Customer
    customer = db_session.query(Customer).filter(Customer.email == event.customer.email).first()
    if not customer:
        logger.info(f"Creating new customer: {event.customer.email}")
        customer = Customer(
            name=event.customer.name,
            email=event.customer.email,
            country=event.customer.country,
            signup_date=event.order_date
        )
        db_session.add(customer)
        db_session.flush() # Flush to populate customer.id

    # 2. Resolve Products and Calculate Total Amount
    order_items = []
    total_amount = 0.0
    
    for item_event in event.items:
        product = db_session.query(Product).filter(Product.name == item_event.product_name).first()
        if not product:
            logger.info(f"Creating new product: {item_event.product_name}")
            product = Product(
                name=item_event.product_name,
                category=item_event.category,
                price=item_event.price,
                stock_quantity=100 # Default stock quantity for auto-created products
            )
            db_session.add(product)
            db_session.flush() # Flush to populate product.id
            
        line_total = item_event.price * item_event.quantity
        total_amount += line_total
        
        order_item = OrderItem(
            product_id=product.id,
            quantity=item_event.quantity,
            unit_price=item_event.price
        )
        order_items.append(order_item)

    # 3. Create Order
    new_order = Order(
        customer_id=customer.id,
        order_date=event.order_date,
        status=event.status,
        total_amount=round(total_amount, 2),
        items=order_items
    )
    db_session.add(new_order)
    db_session.commit()
    logger.info(f"Successfully saved Order (Customer: {customer.email}, Total: ${total_amount:.2f})")

def main():
    logger.info("Starting order consumer microservice...")
    
    # Configure Kafka Consumer
    conf = {
        'bootstrap.servers': BROKER_URL,
        'group.id': 'ecommerce-consumer-group',
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': True
    }
    
    try:
        consumer = Consumer(conf)
        consumer.subscribe([ORDER_TOPIC])
        logger.info(f"Subscribed to Kafka topic '{ORDER_TOPIC}'...")
    except Exception as e:
        logger.error(f"Failed to create/subscribe consumer: {e}")
        return

    try:
        while True:
            msg = consumer.poll(timeout=1.0)
            if msg is None:
                continue
                
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    # End of partition event
                    logger.debug(f"{msg.topic()} [{msg.partition()}] reached end at offset {msg.offset()}")
                elif msg.error():
                    logger.error(f"Kafka error: {msg.error()}")
                continue

            # Process Message
            try:
                payload = msg.value().decode('utf-8')
                logger.info(f"Received message from topic {msg.topic()} partition {msg.partition()}")
                
                # Parse event
                event_data = json.loads(payload)
                event = OrderEvent(**event_data)
                
                # Write to database
                db = SessionLocal()
                try:
                    process_order_event(db, event)
                finally:
                    db.close()
                    
            except Exception as e:
                logger.error(f"Failed to process message: {e}")
                
    except KeyboardInterrupt:
        logger.info("Shutting down consumer...")
    finally:
        consumer.close()
        logger.info("Shutdown complete.")

if __name__ == "__main__":
    main()
