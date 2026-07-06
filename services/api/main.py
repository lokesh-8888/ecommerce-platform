import os
import logging
from datetime import datetime, timezone
from typing import List, Optional
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, select, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base, relationship
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("api")

# Configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ecommerce")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres_password")

DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# SQLAlchemy Async Setup
Base = declarative_base()
engine = create_async_engine(
    DATABASE_URL, 
    pool_size=5, 
    max_overflow=10, 
    pool_pre_ping=True
)
SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

# Async DB Dependency
async def get_db():
    async with SessionLocal() as db:
        try:
            yield db
        finally:
            await db.close()

# SQLAlchemy Models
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

# --- Pydantic Schema Declarations with Examples ---

class ProductSchema(BaseModel):
    id: int = Field(..., description="Unique product ID", example=15)
    name: str = Field(..., description="Product name", example="Coffee Maker #15")
    category: str = Field(..., description="Product category", example="Home & Kitchen")
    price: float = Field(..., description="Unit price of product", example=112.77)

    class Config:
        from_attributes = True

class CustomerSchema(BaseModel):
    id: int = Field(..., description="Unique customer ID", example=9)
    name: str = Field(..., description="Full customer name", example="Daniel Adams")
    email: str = Field(..., description="Customer email address", example="daniel@example.com")
    country: str = Field(..., description="Customer home country", example="UK")

    class Config:
        from_attributes = True

class OrderItemSchema(BaseModel):
    id: int = Field(..., description="Unique item ID", example=1)
    quantity: int = Field(..., description="Quantity ordered", example=2)
    unit_price: float = Field(..., description="Price per unit", example=112.77)
    product: ProductSchema = Field(..., description="Product details")

    class Config:
        from_attributes = True

class OrderSchema(BaseModel):
    id: int = Field(..., description="Unique order ID", example=250)
    order_date: datetime = Field(..., description="Date order was placed")
    status: str = Field(..., description="Order fulfillment status", example="pending")
    total_amount: float = Field(..., description="Total amount paid", example=225.54)
    customer: CustomerSchema = Field(..., description="Purchasing customer profile")
    items: List[OrderItemSchema] = Field(..., description="List of line items")

    class Config:
        from_attributes = True

class TopProductAnalytics(BaseModel):
    product_id: int = Field(..., example=15)
    product_name: str = Field(..., example="Coffee Maker #15")
    product_category: str = Field(..., example="Home & Kitchen")
    total_units_sold: int = Field(..., example=64)
    total_revenue: float = Field(..., example=71217.28)

class DailySalesAnalytics(BaseModel):
    day: str = Field(..., example="2026-07-06")
    total_orders: int = Field(..., example=5)
    daily_revenue: float = Field(..., example=8404.36)

class CustomerLtvAnalytics(BaseModel):
    customer_id: int = Field(..., example=9)
    customer_name: str = Field(..., example="Daniel Adams")
    customer_email: str = Field(..., example="daniel@example.com")
    customer_country: str = Field(..., example="UK")
    total_orders_placed: int = Field(..., example=7)
    customer_lifetime_value: float = Field(..., example=48751.17)
    clv_rank: int = Field(..., example=1)

# --- FastAPI Initialization with Rate Limiting & CORS ---

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(
    title="E-commerce API Service",
    description="Read-only REST API endpoints for orders, details, and business intelligence analytics.",
    version="1.0.0"
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- HTTP Endpoints ---

@app.get("/healthz", status_code=status.HTTP_200_OK)
@limiter.limit("60/minute")
def health_check(request: Request):
    """Simple health state checker."""
    return {"status": "healthy"}

@app.get("/readyz")
@limiter.limit("60/minute")
async def ready_check(request: Request, db: AsyncSession = Depends(get_db)):
    """Kubernetes readiness probe to check database accessibility."""
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Postgres is unreachable"
        )

@app.get("/orders", response_model=List[OrderSchema], summary="Retrieve List of Orders")
@limiter.limit("30/minute")
async def get_orders(
    request: Request,
    status: Optional[str] = Query(None, description="Filter orders by status"),
    start_date: Optional[datetime] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="End date (ISO format)"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns a paginated list of order transactions.
    Supports filtering by order status ('pending', 'delivered', etc.) and date ranges.
    """
    stmt = select(Order)
    
    if status:
        stmt = stmt.where(Order.status == status)
    if start_date:
        stmt = stmt.where(Order.order_date >= start_date)
    if end_date:
        stmt = stmt.where(Order.order_date <= end_date)
        
    stmt = stmt.order_by(Order.order_date.desc()).offset(offset).limit(limit)
    
    # We execute query using relationship loading or let SQLAlchemy default (with eager load)
    # Eager load relationships to prevent N+1 queries under async
    from sqlalchemy.orm import selectinload
    stmt = stmt.options(selectinload(Order.customer), selectinload(Order.items).selectinload(OrderItem.product))
    
    result = await db.execute(stmt)
    orders = result.scalars().all()
    return orders

@app.get("/orders/{order_id}", response_model=OrderSchema, summary="Get Single Order")
@limiter.limit("60/minute")
async def get_order_by_id(request: Request, order_id: int, db: AsyncSession = Depends(get_db)):
    """Fetches full transaction detail for a single order containing customer details and item lists."""
    from sqlalchemy.orm import selectinload
    stmt = select(Order).where(Order.id == order_id).options(
        selectinload(Order.customer),
        selectinload(Order.items).selectinload(OrderItem.product)
    )
    result = await db.execute(stmt)
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(status_code=404, detail=f"Order #{order_id} not found")
    return order

# --- Analytics / Dashboard Metrics ---

@app.get("/analytics/top-products", response_model=List[TopProductAnalytics], summary="Top Products by Revenue")
@limiter.limit("10/minute")
async def get_top_products(
    request: Request,
    limit: int = Query(10, ge=1, le=50, description="Top N products"),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves list of the top products ranked by gross revenue (excluding cancelled orders)."""
    stmt = text("""
        SELECT 
            p.id AS product_id,
            p.name AS product_name,
            p.category AS product_category,
            SUM(oi.quantity) AS total_units_sold,
            SUM(oi.quantity * oi.unit_price) AS total_revenue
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
    result = await db.execute(stmt, {"limit": limit})
    return [dict(row._mapping) for row in result]

@app.get("/analytics/daily-sales", response_model=List[DailySalesAnalytics], summary="Daily Sales Revenue")
@limiter.limit("10/minute")
async def get_daily_sales(
    request: Request,
    days: int = Query(30, ge=1, le=90, description="History window in days"),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves day-by-day sales volume and revenue totals for the last N days."""
    is_sqlite = db.bind.dialect.name == "sqlite"
    
    if is_sqlite:
        stmt = text("""
            SELECT 
                strftime('%Y-%m-%d', o.order_date) AS day,
                COUNT(DISTINCT o.id) AS total_orders,
                SUM(o.total_amount) AS daily_revenue
            FROM 
                orders o
            WHERE 
                o.order_date >= datetime('now', '-' || :days || ' days')
                AND o.status != 'cancelled'
            GROUP BY 
                day
            ORDER BY 
                day DESC;
        """)
    else:
        stmt = text("""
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
        
    result = await db.execute(stmt, {"days": days})
    return [dict(row._mapping) for row in result]

@app.get("/analytics/customer-ltv", response_model=List[CustomerLtvAnalytics], summary="Customer Lifetime Value Ranking")
@limiter.limit("10/minute")
async def get_customer_ltv(
    request: Request,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Ranks all customers based on their cumulative historical spend (Lifetime Value)."""
    stmt = text("""
        SELECT 
            c.id AS customer_id,
            c.name AS customer_name,
            c.email AS customer_email,
            c.country AS customer_country,
            COUNT(DISTINCT o.id) AS total_orders_placed,
            SUM(o.total_amount) AS customer_lifetime_value,
            RANK() OVER (ORDER BY SUM(o.total_amount) DESC) as clv_rank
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
    result = await db.execute(stmt, {"limit": limit})
    return [dict(row._mapping) for row in result]
