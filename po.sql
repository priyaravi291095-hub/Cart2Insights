/*
PROJECT: Cart2Insights – Decoding E-Commerce Performance

SQL ANALYSIS SCRIPT

Database: PostgreSQL
Dataset: Brazilian Olist E-Commerce Dataset

Purpose:
To perform database validation and business-oriented
analysis using SQL.

Technical Validation:
- Foreign Key Constraint Verification

Business Analysis:
- 15 Business Questions covering:
  Order Status, Payments, Sales, Products, Customers,
  Sellers, Delivery Performance and Customer Satisfaction.

Advanced SQL Concepts:
- Multi-table JOINs
- Aggregate Functions
- Subqueries
- Common Table Expressions (CTEs)
- CASE Statements
- Date and Time Functions
- Window Functions (ROW_NUMBER and LAG)
*/

-- Database Validation: Foreign Key Constraints

SELECT
    tc.table_name,
    tc.constraint_name,
    kcu.column_name,
    ccu.table_name AS referenced_table,
    ccu.column_name AS referenced_column
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.constraint_schema = kcu.constraint_schema
    AND tc.table_name = kcu.table_name
JOIN information_schema.constraint_column_usage AS ccu
    ON tc.constraint_name = ccu.constraint_name
    AND tc.constraint_schema = ccu.constraint_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
    AND tc.table_schema = 'public'
ORDER BY tc.table_name, tc.constraint_name;

--- Business Question 1 - Which order statuses have more than 1000 orders?

select
	order_status,
	COUNT(order_id) AS total_orders
FROM olist_orders_dataset
GROUP BY order_status
HAVING COUNT(order_id)>1000
order by total_orders DESC;

---Business Question 2 – How many orders are there for each order status?
select
	order_status,
	count(order_id) as total_orders
from olist_orders_dataset
group by order_status
order by total_orders desc;

---Business Question 3 - Which payment methods are used by customers, and what is the total recorded payment value for each payment method?
select 
	payment_type,
	count(*) as total_payment_records,
	round(sum(payment_value)::numeric, 2) AS total_payment_value
from olist_order_payments_dataset
group by payment_type
order by total_payment_value DESC;

-- Business Question 4:
-- What is the monthly payment value and number of delivered orders?
SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp)::date AS purchase_month,
    COUNT(DISTINCT o.order_id) AS delivered_orders,
    ROUND(SUM(p.payment_value)::numeric, 2) AS total_payment_value
FROM olist_orders_dataset AS o
JOIN olist_order_payments_dataset AS p
    ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
GROUP BY DATE_TRUNC('month', o.order_purchase_timestamp)
ORDER BY purchase_month;


---Business Question 5 Which product categories generate the highest product sales value (excluding freight) from delivered orders?

SELECT
    COALESCE(
        t.product_category_name_english,
        p.product_category_name,
        'uncategorized'
    ) AS product_category,
    COUNT(*) AS total_items_sold,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    ROUND(SUM(oi.price)::numeric, 2) AS total_product_sales
FROM olist_order_items_dataset AS oi
JOIN olist_products_dataset AS p
    ON oi.product_id = p.product_id
JOIN olist_orders_dataset AS o
    ON oi.order_id = o.order_id
LEFT JOIN product_category_name_translation AS t
    ON p.product_category_name = t.product_category_name
WHERE o.order_status = 'delivered'
GROUP BY
    COALESCE(
        t.product_category_name_english,
        p.product_category_name,
        'uncategorized'
    )
ORDER BY total_product_sales DESC;


--- Business Question 6: Which customer states generate the highest total product sales (excluding freight)?
SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(*) AS total_items_sold,
    ROUND(SUM(oi.price)::numeric, 2) AS total_product_sales
FROM olist_orders_dataset AS o
JOIN olist_customers_dataset AS c
    ON o.customer_id = c.customer_id
JOIN olist_order_items_dataset AS oi
    ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_state
ORDER BY total_product_sales DESC;

---Business Question 7: Which customers have placed the highest number of orders, and what is their total spending?
SELECT
    c.customer_unique_id,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.payment_value)::numeric, 2) AS total_spending
FROM olist_customers_dataset AS c
JOIN olist_orders_dataset AS o
    ON c.customer_id = o.customer_id
JOIN olist_order_payments_dataset AS p
    ON o.order_id = p.order_id
WHERE o.order_status = 'delivered'
GROUP BY c.customer_unique_id
HAVING COUNT(DISTINCT o.order_id) > 1
ORDER BY total_orders DESC, total_spending DESC
LIMIT 20;


---Business Question 8 Which sellers generate the highest product sales value (excluding freight) from delivered orders?
SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(*) AS total_items_sold,
    ROUND(SUM(oi.price)::numeric, 2) AS total_product_sales
FROM olist_sellers_dataset AS s
JOIN olist_order_items_dataset AS oi
    ON s.seller_id = oi.seller_id
JOIN olist_orders_dataset AS o
    ON oi.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY
    s.seller_id,
    s.seller_city,
    s.seller_state
ORDER BY total_product_sales DESC
LIMIT 20;



---Business Question 9: What is the average actual delivery time, in days, and how does it compare with the estimated delivery time?
SELECT
    COUNT(*) AS total_delivered_orders,

    ROUND(
        AVG(EXTRACT(EPOCH FROM (
            order_delivered_customer_date - order_purchase_timestamp
        )) / 86400.0)::numeric, 2
    ) AS avg_actual_delivery_days,

    ROUND(
        AVG(EXTRACT(EPOCH FROM (
            order_estimated_delivery_date - order_purchase_timestamp
        )) / 86400.0)::numeric, 2
    ) AS avg_estimated_delivery_days,

    ROUND(
        AVG(EXTRACT(EPOCH FROM (
            order_delivered_customer_date - order_estimated_delivery_date
        )) / 86400.0)::numeric, 2
    ) AS avg_delivery_difference_days

FROM olist_orders_dataset

WHERE order_status = 'delivered'
    AND order_delivered_customer_date IS NOT NULL
    AND order_estimated_delivery_date IS NOT NULL;


---Business Question 10: How many delivered orders arrived early, on the estimated date, or later than the estimated date?

SELECT
    delivery_performance,
    COUNT(*) AS total_orders
FROM (
    SELECT
        CASE
            WHEN order_delivered_customer_date::date >
                 order_estimated_delivery_date::date
                THEN 'Late'

            WHEN order_delivered_customer_date::date <
                 order_estimated_delivery_date::date
                THEN 'Early'

            ELSE 'On Time'
        END AS delivery_performance

    FROM olist_orders_dataset

    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL

) AS delivery_analysis

GROUP BY delivery_performance
ORDER BY total_orders DESC;



---Business Question 11 – Customer Satisfaction Analysis.
SELECT
    review_score,
    COUNT(*) AS total_reviews
FROM olist_order_reviews_dataset
GROUP BY review_score
ORDER BY review_score;


---Business Question 12 – Review Scores vs Delivery Performance
SELECT
    delivery_performance,
    COUNT(*) AS total_reviews,
    ROUND(AVG(review_score)::numeric, 2) AS average_review_score
FROM (
    SELECT
        r.review_score,
        CASE
            WHEN o.order_delivered_customer_date::date >
                 o.order_estimated_delivery_date::date
                THEN 'Late'
            WHEN o.order_delivered_customer_date::date <
                 o.order_estimated_delivery_date::date
                THEN 'Early'
            ELSE 'On Time'
        END AS delivery_performance

    FROM olist_order_reviews_dataset AS r

    JOIN olist_orders_dataset AS o
        ON r.order_id = o.order_id

    WHERE o.order_status = 'delivered'
      AND r.review_score IS NOT NULL
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL

) AS review_delivery_analysis

GROUP BY delivery_performance
ORDER BY average_review_score DESC;


---Business Question 13 – Advanced Sales Analysis.
---Which are the top 3 product categories by product sales value (excluding freight) in each customer state?
WITH category_sales AS (

    SELECT
        c.customer_state,

        COALESCE(
            t.product_category_name_english,
            p.product_category_name,
            'uncategorized'
        ) AS product_category,

        ROUND(SUM(oi.price)::numeric, 2) AS total_product_sales

    FROM olist_orders_dataset AS o

    JOIN olist_customers_dataset AS c
        ON o.customer_id = c.customer_id

    JOIN olist_order_items_dataset AS oi
        ON o.order_id = oi.order_id

    JOIN olist_products_dataset AS p
        ON oi.product_id = p.product_id

    LEFT JOIN product_category_name_translation AS t
        ON p.product_category_name = t.product_category_name

    WHERE o.order_status = 'delivered'

    GROUP BY
        c.customer_state,
        COALESCE(
            t.product_category_name_english,
            p.product_category_name,
            'uncategorized'
        )
),

ranked_categories AS (

    SELECT
        customer_state,
        product_category,
        total_product_sales,

        ROW_NUMBER() OVER (
            PARTITION BY customer_state
            ORDER BY total_product_sales DESC, product_category
        ) AS category_rank

    FROM category_sales
)

SELECT
    customer_state,
    product_category,
    total_product_sales,
    category_rank

FROM ranked_categories

WHERE category_rank <= 3

ORDER BY customer_state, category_rank;

---Business Question 14: How does the monthly product sales value from delivered orders change compared with the previous calendar month?
WITH monthly_sales AS (

    SELECT
        DATE_TRUNC('month', o.order_purchase_timestamp)::date
            AS sales_month,

        SUM(oi.price)::numeric AS monthly_product_sales

    FROM olist_orders_dataset AS o

    JOIN olist_order_items_dataset AS oi
        ON o.order_id = oi.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY 1
),

month_calendar AS (

    SELECT
        GENERATE_SERIES(
            (SELECT MIN(sales_month)::timestamp FROM monthly_sales),
            (SELECT MAX(sales_month)::timestamp FROM monthly_sales),
            INTERVAL '1 month'
        )::date AS sales_month
),

complete_monthly_sales AS (

    SELECT
        mc.sales_month,
        COALESCE(ms.monthly_product_sales, 0::numeric)
            AS monthly_product_sales

    FROM month_calendar AS mc

    LEFT JOIN monthly_sales AS ms
        ON mc.sales_month = ms.sales_month
),

monthly_comparison AS (

    SELECT
        sales_month,
        monthly_product_sales,

        LAG(monthly_product_sales) OVER (
            ORDER BY sales_month
        ) AS previous_month_sales

    FROM complete_monthly_sales
)

SELECT
    sales_month,

    ROUND(monthly_product_sales, 2)
        AS current_month_sales,

    ROUND(previous_month_sales, 2)
        AS previous_month_sales,

    ROUND(
        monthly_product_sales - previous_month_sales,
        2
    ) AS sales_change,

    CASE
        WHEN previous_month_sales IS NULL
             OR previous_month_sales = 0
            THEN NULL
        ELSE ROUND(
            (
                (monthly_product_sales - previous_month_sales)
                / previous_month_sales
            ) * 100,
            2
        )
    END AS growth_percentage

FROM monthly_comparison

ORDER BY sales_month;

---Business Question 15: How do one-time customers and repeat customers compare in terms of customer count, delivered orders and total spending?
WITH customer_purchase_summary AS (

    SELECT
        c.customer_unique_id,

        COUNT(DISTINCT o.order_id) AS total_orders,

        COALESCE(
            SUM(p.payment_value),
            0
        ) AS total_spending

    FROM olist_customers_dataset AS c

    JOIN olist_orders_dataset AS o
        ON c.customer_id = o.customer_id

    LEFT JOIN olist_order_payments_dataset AS p
        ON o.order_id = p.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY c.customer_unique_id
),

customer_segments AS (

    SELECT
        customer_unique_id,
        total_orders,
        total_spending,

        CASE
            WHEN total_orders = 1
                THEN 'One-time Customer'
            ELSE 'Repeat Customer'
        END AS customer_type

    FROM customer_purchase_summary
)

SELECT
    customer_type,

    COUNT(*) AS total_customers,

    SUM(total_orders) AS total_delivered_orders,

    ROUND(
        SUM(total_spending)::numeric, 2
    ) AS total_spending,

    ROUND(
        AVG(total_spending)::numeric, 2
    ) AS average_spending_per_customer

FROM customer_segments

GROUP BY customer_type

ORDER BY total_customers DESC;