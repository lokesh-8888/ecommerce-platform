-- v_sales_summary provides a denormalized flat schema of the sales history,
-- pre-joining orders, order items, customers, and products.
-- This serves as a simplified, high-performance data model for Power BI ingestion.

CREATE OR REPLACE VIEW v_sales_summary AS
SELECT 
    oi.id AS order_item_id,
    o.id AS order_id,
    o.order_date,
    o.status AS order_status,
    c.id AS customer_id,
    c.name AS customer_name,
    c.email AS customer_email,
    c.country AS customer_country,
    p.id AS product_id,
    p.name AS product_name,
    p.category AS product_category,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS item_revenue,
    o.total_amount AS order_total_amount
FROM 
    order_items oi
JOIN 
    orders o ON oi.order_id = o.id
JOIN 
    customers c ON o.customer_id = c.id
JOIN 
    products p ON oi.product_id = p.id;
