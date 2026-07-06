import os
import uuid
import pytest
from datetime import datetime
from main import generate_order_event, write_healthcheck_file, OrderEvent, PRODUCT_PRICES, HEALTHCHECK_FILE_PATH

def test_generate_order_event():
    """Test that order event generation creates valid OrderEvent with valid values."""
    event = generate_order_event()
    
    assert isinstance(event, OrderEvent)
    
    # Check ID structure
    assert isinstance(event.order_id, str)
    assert uuid.UUID(event.order_id) # Should be valid UUID
    
    # Check bounds
    assert 1 <= event.customer_id <= 50
    assert 1 <= event.product_id <= 30
    assert 1 <= event.quantity <= 5
    assert event.status in ["pending", "processing", "shipped", "delivered", "cancelled"]
    
    # Check timestamp format
    dt = datetime.fromisoformat(event.timestamp)
    assert dt is not None
    
    # Check price consistency (allowing ±5% variation)
    base_price = PRODUCT_PRICES[event.product_id]
    min_allowed = base_price * 0.949 # slightly below 0.95 due to float rounding
    max_allowed = base_price * 1.051 # slightly above 1.05
    assert min_allowed <= event.unit_price <= max_allowed

def test_write_healthcheck_file(tmp_path):
    """Test that writing the healthcheck file saves a valid timestamp."""
    # Temporarily override healthcheck file path
    temp_file = tmp_path / "healthcheck_test.txt"
    
    # We patch the import module attribute or use environment variable or global variable
    import main
    original_path = main.HEALTHCHECK_FILE_PATH
    main.HEALTHCHECK_FILE_PATH = str(temp_file)
    
    try:
        write_healthcheck_file()
        
        # Verify file creation and content
        assert temp_file.exists()
        with open(temp_file, "r") as f:
            content = f.read()
            
        # Should be a parseable ISO timestamp
        dt = datetime.fromisoformat(content)
        assert dt is not None
    finally:
        main.HEALTHCHECK_FILE_PATH = original_path
