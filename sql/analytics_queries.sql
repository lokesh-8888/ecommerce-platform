-- analytics_queries.sql
-- Premium SQL queries for Power BI dashboard integration and reporting

--------------------------------------------------------------------------------
-- Query 1: Top 10 products by total revenue
-- Purpose: Identifies the best-selling products to optimize stock and marketing.
--------------------------------------------------------------------------------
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
    o.status != 'cancelled' -- Exclude cancelled orders from revenue calculation
GROUP BY 
    p.id, p.name, p.category
ORDER BY 
    total_revenue DESC
LIMIT 10;


--------------------------------------------------------------------------------
-- Query 2: Daily order volume and revenue for the last 30 days
-- Purpose: Monitors daily sales velocity, order count, and total gross revenue.
--------------------------------------------------------------------------------
SELECT 
    o.order_date::date AS day,
    COUNT(DISTINCT o.id) AS total_orders,
    SUM(o.total_amount) AS daily_revenue
FROM 
    orders o
WHERE 
    o.order_date >= CURRENT_DATE - INTERVAL '30 days'
    AND o.status != 'cancelled'
GROUP BY 
    o.order_date::date
ORDER BY 
    day DESC;


--------------------------------------------------------------------------------
-- Query 3: Customer lifetime value (CLV) ranking
-- Purpose: Ranks customers by total historical spend to identify high-value users.
--------------------------------------------------------------------------------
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
    customer_lifetime_value DESC;


--------------------------------------------------------------------------------
-- Query 4: Order status breakdown (count and % by status)
-- Purpose: Gives operational insight into order processing and cancellation rates.
--------------------------------------------------------------------------------
SELECT 
    o.status,
    COUNT(*) AS status_count,
    ROUND(
        (COUNT(*)::numeric / (SELECT COUNT(*) FROM orders)) * 100, 
        2
    ) AS status_percentage
FROM 
    orders o
GROUP BY 
    o.status
ORDER BY 
    status_count DESC;


--------------------------------------------------------------------------------
-- Query 5: Revenue by product category, month over month
-- Purpose: Compares monthly category revenue against the previous month (MoM % growth).
--------------------------------------------------------------------------------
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
    ROUND(current_month_revenue, 2) AS revenue,
    ROUND(previous_month_revenue, 2) AS prev_month_revenue,
    ROUND(
        ((current_month_revenue - COALESCE(previous_month_revenue, 0)) / 
        NULLIF(previous_month_revenue, 0)) * 100, 
        2
    ) AS mom_growth_percentage
FROM 
    monthly_revenue_with_lag
ORDER BY 
    product_category, 
    order_month DESC;
