-- =====================================================================
-- MASAI Capstone Project-1: Blinkit Quick-Commerce Delivery Bottleneck
-- Part C - Diagnostic queries in SQL (queries.sql)
-- Requires MySQL 8.0 or later (common table expressions and window functions).
--
-- Definitions used in every query below:
--   compliant order : delivery_minutes <= 10 (within_10_min = 1)
--   late order      : delivery_minutes > 10
--   compliance_pct  : ROUND(100.0 * SUM(within_10_min) / COUNT(*), 1)
--   avg_delivery_minutes : ROUND(AVG(delivery_minutes), 2)
--   Day parts (stored in orders.day_part): Morning 6-10, Afternoon 11-15,
--   Evening 16-20, Late night 21-23.
-- Note: clusters are reached through dark_stores, categories through categories.
-- =====================================================================

USE blinkit_ops;


-- C1
-- By city: one row per city.
SELECT
    c.city,
    COUNT(*)                                                AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)       AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2)                       AS avg_delivery_minutes
FROM orders o
JOIN dark_stores s ON o.store_id = s.store_id
JOIN clusters c    ON s.cluster_id = c.cluster_id
GROUP BY c.city
ORDER BY c.city;


-- C2
-- By hour: one row per order_hour (18 rows), ordered by hour.
SELECT
    o.order_hour,
    COUNT(*)                                                AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)       AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2)                       AS avg_delivery_minutes
FROM orders o
GROUP BY o.order_hour
ORDER BY o.order_hour;


-- C3
-- By cluster: one row per cluster, ordered by compliance ascending.
SELECT
    c.cluster_name,
    c.city,
    COUNT(*)                                                AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)       AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2)                       AS avg_delivery_minutes
FROM orders o
JOIN dark_stores s ON o.store_id = s.store_id
JOIN clusters c    ON s.cluster_id = c.cluster_id
GROUP BY c.cluster_id, c.cluster_name, c.city
ORDER BY compliance_pct ASC, c.cluster_name;


-- C4
-- By category: one row per category, ordered by compliance ascending.
SELECT
    cat.category_name,
    COUNT(*)                                                AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)       AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2)                       AS avg_delivery_minutes
FROM orders o
JOIN categories cat ON o.category_id = cat.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY compliance_pct ASC, cat.category_name;


-- C5
-- The three bottleneck patterns: the three (cluster_name, day_part) cells with
-- the lowest compliance, among cells with at least 100 orders.
-- The first CTE builds each cell and keeps only qualifying cells (HAVING).
-- The second CTE ranks the qualifying cells with RANK() by compliance ascending.
WITH cells AS (
    SELECT
        c.cluster_name,
        o.day_part,
        COUNT(*)                                            AS orders,
        ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)   AS compliance_pct
    FROM orders o
    JOIN dark_stores s ON o.store_id = s.store_id
    JOIN clusters c    ON s.cluster_id = c.cluster_id
    GROUP BY c.cluster_name, o.day_part
    HAVING COUNT(*) >= 100
),
ranked AS (
    SELECT
        cluster_name,
        day_part,
        orders,
        compliance_pct,
        RANK() OVER (ORDER BY compliance_pct ASC)           AS rnk
    FROM cells
)
SELECT cluster_name, day_part, orders, compliance_pct, rnk
FROM ranked
WHERE rnk <= 3
ORDER BY rnk, cluster_name;


-- C6
-- Worst cluster in each city: the rank-1 (lowest compliance) cluster per city.
-- The CTE computes cluster-level compliance, RANK() is partitioned by city.
WITH cluster_stats AS (
    SELECT
        c.city,
        c.cluster_name,
        COUNT(*)                                            AS orders,
        ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)   AS compliance_pct
    FROM orders o
    JOIN dark_stores s ON o.store_id = s.store_id
    JOIN clusters c    ON s.cluster_id = c.cluster_id
    GROUP BY c.cluster_id, c.city, c.cluster_name
),
ranked AS (
    SELECT
        city,
        cluster_name,
        orders,
        compliance_pct,
        RANK() OVER (PARTITION BY city ORDER BY compliance_pct ASC) AS rnk
    FROM cluster_stats
)
SELECT city, cluster_name, orders, compliance_pct
FROM ranked
WHERE rnk = 1
ORDER BY city;


-- C7
-- Stores far below the network: stores whose compliance is more than 20
-- percentage points below the overall compliance of all orders.
-- The CTE computes store-level compliance, the subquery in WHERE computes the
-- overall compliance. The test uses unrounded values, the shown value is rounded.
-- A store with no orders has no compliance figure, so it cannot appear here.
WITH store_stats AS (
    SELECT
        s.store_id,
        s.store_name,
        COUNT(*)                                            AS orders,
        100.0 * SUM(o.within_10_min) / COUNT(*)             AS compliance_raw
    FROM orders o
    JOIN dark_stores s ON o.store_id = s.store_id
    GROUP BY s.store_id, s.store_name
)
SELECT
    store_id,
    store_name,
    orders,
    ROUND(compliance_raw, 1)                                AS compliance_pct
FROM store_stats
WHERE compliance_raw < (
        SELECT 100.0 * SUM(within_10_min) / COUNT(*)
        FROM orders
    ) - 20
ORDER BY compliance_raw ASC, store_id;


-- C8
-- Weekly trend: one row per city and order_week (16 rows), ordered by city then week.
SELECT
    c.city,
    o.order_week,
    COUNT(*)                                                AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1)       AS compliance_pct
FROM orders o
JOIN dark_stores s ON o.store_id = s.store_id
JOIN clusters c    ON s.cluster_id = c.cluster_id
GROUP BY c.city, o.order_week
ORDER BY c.city, o.order_week;


-- C9
-- Where the late orders are: late orders only, one row per
-- (cluster_name, day_part) cell, top 3 by number of late orders.
SELECT
    c.cluster_name,
    o.day_part,
    COUNT(*)                                                AS late_orders,
    SUM(o.order_value_inr)                                  AS late_order_value_inr
FROM orders o
JOIN dark_stores s ON o.store_id = s.store_id
JOIN clusters c    ON s.cluster_id = c.cluster_id
WHERE o.delivery_minutes > 10
GROUP BY c.cluster_name, o.day_part
ORDER BY late_orders DESC, c.cluster_name, o.day_part
LIMIT 3;


-- C9b
-- Total number of late orders over the whole table.
SELECT COUNT(*) AS total_late_orders
FROM orders
WHERE delivery_minutes > 10;


-- C10a
-- Selectivity inputs: total rows and distinct values of five columns.
-- selectivity = distinct values / total rows (computed in the README).
SELECT
    COUNT(*)                        AS total_rows,
    COUNT(DISTINCT order_id)        AS distinct_order_id,
    COUNT(DISTINCT store_id)        AS distinct_store_id,
    COUNT(DISTINCT category_id)     AS distinct_category_id,
    COUNT(DISTINCT order_hour)      AS distinct_order_hour,
    COUNT(DISTINCT day_part)        AS distinct_day_part
FROM orders;


-- C10b
-- Build the composite index on (store_id, order_hour), then list the indexes on orders.
-- Run CREATE INDEX only once: a second run fails because the name already exists.
CREATE INDEX idx_orders_store_hour ON orders (store_id, order_hour);

SHOW INDEX FROM orders;


-- C10c
-- Evidence for the three filters (read the key / key_len columns in EXPLAIN):
-- store_id = 5 uses only the first index column,
-- store_id = 5 AND order_hour = 19 uses both columns left to right,
-- order_hour = 19 skips the leading column, so the index cannot be searched directly.
EXPLAIN SELECT * FROM orders WHERE store_id = 5;

EXPLAIN SELECT * FROM orders WHERE store_id = 5 AND order_hour = 19;

EXPLAIN SELECT * FROM orders WHERE order_hour = 19;

-- ============================================================
-- D1-H2: Fresh Produce category hypothesis
-- Exclude Koramangala-HSR / Afternoon bottleneck cell
-- ============================================================

WITH filtered_orders AS (
    SELECT
        o.within_10_min,
        c.category_name
    FROM orders o
    JOIN categories c
        ON o.category_id = c.category_id
    JOIN dark_stores ds
        ON o.store_id = ds.store_id
    JOIN clusters cl
        ON ds.cluster_id = cl.cluster_id
    WHERE NOT (
        cl.cluster_name = 'Koramangala-HSR'
        AND o.day_part = 'Afternoon'
    )
)
SELECT
    CASE
        WHEN category_name = 'Fresh Produce'
            THEN 'Fresh Produce'
        ELSE 'All other categories'
    END AS category_group,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(within_10_min) / COUNT(*), 2)
        AS compliance_pct
FROM filtered_orders
GROUP BY category_group
ORDER BY category_group;