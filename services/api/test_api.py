import pytest
import pytest_asyncio
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from main import Base, Customer, Product, Order, OrderItem, app, get_db

# --- 1. Database Fixture for Testing (Async SQLite) ---

@pytest_asyncio.fixture(scope="function")
async def db_session():
    """Initializes in-memory SQLite database, tables, and test records."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    
    async with session_factory() as session:
        # Populate Mock Data
        test_customer = Customer(
            id=1,
            name="John Doe",
            email="john@example.com",
            signup_date=datetime.now(timezone.utc),
            country="USA"
        )
        test_product = Product(
            id=1,
            name="Smartphone X #1",
            category="Electronics",
            price=100.00,
            stock_quantity=50
        )
        
        session.add(test_customer)
        session.add(test_product)
        await session.flush()
        
        test_order = Order(
            id=1,
            customer_id=1,
            order_date=datetime.now(timezone.utc),
            status="delivered",
            total_amount=200.00
        )
        session.add(test_order)
        await session.flush()
        
        test_item = OrderItem(
            id=1,
            order_id=1,
            product_id=1,
            quantity=2,
            unit_price=100.00
        )
        session.add(test_item)
        await session.commit()
        
    async with session_factory() as session:
        yield session
        
    await engine.dispose()

@pytest_asyncio.fixture(scope="function")
async def client(db_session):
    """FastAPI AsyncClient overriding database dependency to use in-memory SQLite session."""
    
    async def override_get_db():
        yield db_session
        
    app.dependency_overrides[get_db] = override_get_db
    
    # We disable rate limiting during testing to prevent 429 exceptions
    app.state.limiter.enabled = False
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
        
    app.dependency_overrides.clear()


# --- 2. Endpoint Test Cases ---

@pytest.mark.asyncio
async def test_health_endpoint(client):
    """GET /healthz returns healthy status."""
    response = await client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

@pytest.mark.asyncio
async def test_readiness_endpoint(client):
    """GET /readyz returns readiness state."""
    response = await client.get("/readyz")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}

@pytest.mark.asyncio
async def test_get_orders(client):
    """GET /orders retrieves the populated order list."""
    response = await client.get("/orders")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == 1
    assert data[0]["customer"]["name"] == "John Doe"
    assert data[0]["items"][0]["product"]["name"] == "Smartphone X #1"

@pytest.mark.asyncio
async def test_get_order_by_id(client):
    """GET /orders/{id} retrieves a specific order, and returns 404 for missing IDs."""
    # Valid ID
    response = await client.get("/orders/1")
    assert response.status_code == 200
    assert response.json()["id"] == 1
    
    # Invalid ID
    response_404 = await client.get("/orders/999")
    assert response_404.status_code == 404
    assert "not found" in response_404.json()["detail"]

@pytest.mark.asyncio
async def test_analytics_top_products(client):
    """GET /analytics/top-products returns best-selling products."""
    response = await client.get("/analytics/top-products")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["product_name"] == "Smartphone X #1"
    assert data[0]["total_revenue"] == 200.00

@pytest.mark.asyncio
async def test_analytics_daily_sales(client):
    """GET /analytics/daily-sales returns daily sales report."""
    response = await client.get("/analytics/daily-sales")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["total_orders"] == 1
    assert data[0]["daily_revenue"] == 200.00

@pytest.mark.asyncio
async def test_analytics_customer_ltv(client):
    """GET /analytics/customer-ltv returns customer ranking by LTV."""
    response = await client.get("/analytics/customer-ltv")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["customer_name"] == "John Doe"
    assert data[0]["customer_lifetime_value"] == 200.00
