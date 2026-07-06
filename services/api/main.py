import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import create_engine, text, Column, Integer, String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session
from pydantic import BaseModel, Field
from typing import List, Optional

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("order-api")

# Configuration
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
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# DB Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# SQLAlchemy DB Models (identical to consumer for compatibility)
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

class Order(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey('customers.id'), nullable=False)
    order_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(20), nullable=False)
    total_amount = Column(Numeric(10, 2), nullable=False)
    
    customer = relationship("Customer", back_populates="orders")
    items = relationship("OrderItem", back_populates="order")

class OrderItem(Base):
    __tablename__ = 'order_items'
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    
    order = relationship("Order", back_populates="items")
    product = relationship("Product")

# FastAPI App Setup
app = FastAPI(
    title="E-commerce Analytics API",
    description="FastAPI service for querying orders, customers, and business intelligence metrics.",
    version="1.0.0"
)

# Pydantic Schemas for API responses
class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    price: float
    
    class Config:
        from_attributes = True

class CustomerOut(BaseModel):
    id: int
    name: str
    email: str
    country: str
    
    class Config:
        from_attributes = True

class OrderItemOut(BaseModel):
    id: int
    product: ProductOut
    quantity: int
    unit_price: float
    
    class Config:
        from_attributes = True

class OrderOut(BaseModel):
    id: int
    customer: CustomerOut
    order_date: datetime
    status: str
    total_amount: float
    items: List[OrderItemOut]
    
    class Config:
        from_attributes = True

# --- API Endpoints ---

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """API health status and DB connectivity check."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Database connection failed")

@app.get("/orders", response_model=List[OrderOut])
def get_orders(
    status: Optional[str] = Query(None, description="Filter by order status"),
    limit: int = Query(50, ge=1, le=100, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: Session = Depends(get_db)
):
    """Retrieve list of orders with optional status filter and pagination."""
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    
    # Order by date descending to see newest first
    orders = query.order_by(Order.order_date.desc()).offset(offset).limit(limit).all()
    return orders

@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order_by_id(order_id: int, db: Session = Depends(get_db)):
    """Fetch detail view of a single order by ID."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail=f"Order #{order_id} not found")
    return order

# --- Business Intelligence / Metric Endpoints ---

@app.get("/metrics/top-products")
def get_top_products(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    """Returns top products by gross revenue."""
    query = text("""
        SELECT 
            p.id AS product_id,
            p.name AS product_name,
            p.category AS product_category,
            SUM(oi.quantity)::int AS total_units_sold,
            SUM(oi.quantity * oi.unit_price)::float AS total_revenue
        FROM 
            order_items oi
        JOIN 
            products p ON oi.product_id = p.id
        JOIN 
            orders o ON oi.order_id = o.id
        WHERE 
            o.status != 'cancelled'
        GROUP BY 
            p.id, p.name, p.category
        ORDER BY 
            total_revenue DESC
        LIMIT :limit;
    """)
    result = db.execute(query, {"limit": limit})
    return [dict(row._mapping) for row in result]

@app.get("/metrics/daily-sales")
def get_daily_sales(days: int = Query(30, ge=1, le=90), db: Session = Depends(get_db)):
    """Returns daily order volume and revenue for the last N days."""
    query = text("""
        SELECT 
            o.order_date::date::text AS day,
            COUNT(DISTINCT o.id)::int AS total_orders,
            SUM(o.total_amount)::float AS daily_revenue
        FROM 
            orders o
        WHERE 
            o.order_date >= CURRENT_DATE - CAST(:days || ' days' AS INTERVAL)
            AND o.status != 'cancelled'
        GROUP BY 
            o.order_date::date
        ORDER BY 
            day DESC;
    """)
    result = db.execute(query, {"days": days})
    return [dict(row._mapping) for row in result]

@app.get("/metrics/customer-clv")
def get_customer_clv(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    """Returns customers ranked by Customer Lifetime Value (CLV)."""
    query = text("""
        SELECT 
            c.id AS customer_id,
            c.name AS customer_name,
            c.email AS customer_email,
            c.country AS customer_country,
            COUNT(DISTINCT o.id)::int AS total_orders_placed,
            SUM(o.total_amount)::float AS customer_lifetime_value,
            RANK() OVER (ORDER BY SUM(o.total_amount) DESC)::int as clv_rank
        FROM 
            customers c
        JOIN 
            orders o ON o.customer_id = c.id
        WHERE 
            o.status != 'cancelled'
        GROUP BY 
            c.id, c.name, c.email, c.country
        ORDER BY 
            customer_lifetime_value DESC
        LIMIT :limit;
    """)
    result = db.execute(query, {"limit": limit})
    return [dict(row._mapping) for row in result]

@app.get("/metrics/status-breakdown")
def get_status_breakdown(db: Session = Depends(get_db)):
    """Returns count and percentage breakdown of order statuses."""
    query = text("""
        SELECT 
            o.status,
            COUNT(*)::int AS status_count,
            ROUND(
                (COUNT(*)::numeric / (SELECT COUNT(*) FROM orders)) * 100, 
                2
            )::float AS status_percentage
        FROM 
            orders o
        GROUP BY 
            o.status
        ORDER BY 
            status_count DESC;
    """)
    result = db.execute(query)
    return [dict(row._mapping) for row in result]

@app.get("/metrics/category-growth")
def get_category_growth(db: Session = Depends(get_db)):
    """Returns product category revenue month-over-month and growth percentage."""
    query = text("""
        WITH monthly_category_revenue AS (
            SELECT 
                p.category AS product_category,
                DATE_TRUNC('month', o.order_date)::date AS order_month,
                SUM(oi.quantity * oi.unit_price) AS current_month_revenue
            FROM 
                order_items oi
            JOIN 
                products p ON oi.product_id = p.id
            JOIN 
                orders o ON oi.order_id = o.id
            WHERE 
                o.status != 'cancelled'
            GROUP BY 
                p.category, 
                DATE_TRUNC('month', o.order_date)::date
        ),
        monthly_revenue_with_lag AS (
            SELECT 
                product_category,
                order_month,
                current_month_revenue,
                LAG(current_month_revenue) OVER (
                    PARTITION BY product_category 
                    ORDER BY order_month
                ) AS previous_month_revenue
            FROM 
                monthly_category_revenue
        )
        SELECT 
            product_category,
            TO_CHAR(order_month, 'YYYY-MM') AS month,
            ROUND(current_month_revenue, 2)::float AS revenue,
            ROUND(previous_month_revenue, 2)::float AS prev_month_revenue,
            ROUND(
                ((current_month_revenue - COALESCE(previous_month_revenue, 0)) / 
                NULLIF(previous_month_revenue, 0)) * 100, 
                2
            )::float AS mom_growth_percentage
        FROM 
            monthly_revenue_with_lag
        ORDER BY 
            product_category, 
            order_month DESC;
    """)
    result = db.execute(query)
    return [dict(row._mapping) for row in result]
