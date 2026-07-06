import pytest
import pytest_asyncio
from datetime import datetime, timezone
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from main import Base, Customer, Product, Order, OrderItem, save_order_to_db, OrderEvent

# --- 1. Unit Tests for Pydantic Validation ---

def test_order_event_validation_success():
    """Verify that a valid order event payload parses successfully."""
    valid_data = {
        "order_id": "101",
        "customer_id": 5,
        "product_id": 12,
        "quantity": 3,
        "unit_price": 720.33,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "pending"
    }
    event = OrderEvent(**valid_data)
    assert event.order_id == "101"
    assert event.customer_id == 5
    assert event.product_id == 12
    assert event.quantity == 3
    assert event.unit_price == 720.33
    assert event.status == "pending"

def test_order_event_validation_failure():
    """Verify validation boundaries and failures."""
    invalid_data = {
        "order_id": "101",
        "customer_id": 0, # Should be >= 1
        "product_id": 35, # Should be <= 30
        "quantity": 10,  # Should be <= 5
        "unit_price": -5.0, # Should be > 0
        "timestamp": "invalid-date",
        "status": "pending"
    }
    
    with pytest.raises(ValidationError) as excinfo:
        OrderEvent(**invalid_data)
        
    errors = excinfo.value.errors()
    field_names = [err["loc"][0] for err in errors]
    
    assert "customer_id" in field_names
    assert "product_id" in field_names
    assert "quantity" in field_names
    assert "unit_price" in field_names


# --- 2. Database Write Logic Tests using Async SQLite ---

@pytest_asyncio.fixture
async def db_session():
    """Fixture supplying an in-memory SQLite connection with initialized tables."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        
    await engine.dispose()

@pytest.mark.asyncio
async def test_save_order_to_db_creates_records(db_session):
    """Verify save_order_to_db successfully inserts customer, product, order, and items."""
    event = OrderEvent(
        order_id="250",
        customer_id=10,
        product_id=15,
        quantity=2,
        unit_price=1112.77,
        timestamp=datetime.now(timezone.utc).isoformat(),
        status="pending"
    )
    
    # Run DB write logic
    await save_order_to_db(db_session, event)
    
    # Verify Customer creation
    customer_stmt = select(Customer).where(Customer.id == 10)
    customer = (await db_session.execute(customer_stmt)).scalar_one_or_none()
    assert customer is not None
    assert customer.name == "Customer #10"
    assert customer.email == "customer_10@example.com"
    
    # Verify Product creation
    product_stmt = select(Product).where(Product.id == 15)
    product = (await db_session.execute(product_stmt)).scalar_one_or_none()
    assert product is not None
    assert product.name == "Product #15"
    assert float(product.price) == 1112.77
    
    # Verify Order insertion
    order_stmt = select(Order).where(Order.customer_id == 10)
    orders_list = (await db_session.execute(order_stmt)).scalars().all()
    assert len(orders_list) == 1
    assert float(orders_list[0].total_amount) == round(2 * 1112.77, 2)
    
    # Verify OrderItem insertion
    item_stmt = select(OrderItem).where(OrderItem.order_id == orders_list[0].id)
    item = (await db_session.execute(item_stmt)).scalar_one_or_none()
    assert item is not None
    assert item.product_id == 15
    assert item.quantity == 2
    assert float(item.unit_price) == 1112.77
