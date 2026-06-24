-- 1. A top 3 legtöbbet költő ügyfél megkeresése explicit JOIN-nal
SELECT
    u.id AS user_id,
    u.name,
    u.email,
    SUM(o.total_amount) AS total_spent,
    COUNT(o.id) AS total_orders
FROM users u
INNER JOIN orders o ON u.id = o.user_id
WHERE o.status = 'completed'
GROUP BY u.id, u.name, u.email
ORDER BY total_spent DESC
LIMIT 3;

-- 2. Havi bevételi statisztikák (SQLite strftime függvénnyel)
SELECT
    strftime('%Y-%m', created_at) AS month,
    COUNT(id) AS total_orders_processed,
    SUM(total_amount) AS monthly_revenue
FROM orders
WHERE status = 'completed'
GROUP BY month
ORDER BY month DESC;

-- 3. HALADÓ: Termékek népszerűségi rangsora Window Function (DENSE_RANK) segítségével
SELECT
    p.id AS product_id,
    p.name AS product_name,
    SUM(oi.quantity) AS total_units_sold,
    DENSE_RANK() OVER (ORDER BY SUM(oi.quantity) DESC) AS popularity_rank
FROM products p
LEFT JOIN order_items oi ON p.id = oi.product_id
INNER JOIN orders o ON oi.order_id = o.id
WHERE o.status = 'completed'
GROUP BY p.id, p.name
ORDER BY popularity_rank;