-- v_sales_summary: joins orders, order_items, products, and customers into a single flat view
DROP VIEW IF EXISTS v_sales_summary CASCADE;
CREATE OR REPLACE VIEW v_sales_summary AS
SELECT 
    o.id AS order_id,
    o.order_date,
    DATE(o.order_date) AS order_day,
    o.status,
    c.name AS customer_name,
    c.country AS customer_country,
    p.name AS product_name,
    p.category AS product_category,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS line_total
FROM 
    order_items oi
JOIN 
    orders o ON oi.order_id = o.id
JOIN 
    customers c ON o.customer_id = c.id
JOIN 
    products p ON oi.product_id = p.id;

-- v_daily_sales: daily order volume and revenue for the last 90 days
CREATE OR REPLACE VIEW v_daily_sales AS
SELECT 
    o.order_date::date AS date,
    COUNT(DISTINCT o.id) AS total_orders,
    SUM(o.total_amount)::numeric(10, 2) AS total_revenue
FROM 
    orders o
WHERE 
    o.order_date >= CURRENT_DATE - INTERVAL '90 days'
    AND o.status != 'cancelled'
GROUP BY 
    o.order_date::date
ORDER BY 
    date DESC;

-- v_top_products: top products ranked by gross revenue
CREATE OR REPLACE VIEW v_top_products AS
SELECT 
    p.name AS product_name,
    p.category,
    SUM(oi.quantity)::int AS total_quantity_sold,
    SUM(oi.quantity * oi.unit_price)::numeric(10, 2) AS total_revenue
FROM 
    order_items oi
JOIN 
    products p ON oi.product_id = p.id
JOIN 
    orders o ON oi.order_id = o.id
WHERE 
    o.status != 'cancelled'
GROUP BY 
    p.name, p.category
ORDER BY 
    total_revenue DESC;
