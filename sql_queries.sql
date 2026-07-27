-- Q1: Overall RTO rate monthly trend (last 12 months)
SELECT 
    strftime('%Y-%m', order_date) as month,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;

-- Q2: RTO rate by payment mode (COD vs. prepaid)
SELECT 
    payment_mode,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1;

-- Q3A: RTO rate by city tier
SELECT 
    city_tier,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1;

-- Q3B: RTO rate by top 20 pincodes
SELECT 
    pincode,
    customer_city,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1, 2
ORDER BY shipped_count DESC
LIMIT 20;

-- Q4: RTO rate by category and outlier check
SELECT 
    category,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY rto_rate_pct DESC;

-- Q5: Is there a statistically meaningful MoM change vs. rolling 3-month baseline?
WITH monthly_rto AS (
    SELECT 
        strftime('%Y-%m', order_date) as month,
        COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
        COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
        CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100 as rto_rate
    FROM order_analysis_view
    WHERE status IN ('Delivered', 'RTO')
    GROUP BY 1
)
SELECT 
    month,
    ROUND(rto_rate, 2) as monthly_rto_rate,
    ROUND(AVG(rto_rate) OVER (
        ORDER BY month 
        ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING
    ), 2) as rolling_3m_baseline,
    ROUND(rto_rate - AVG(rto_rate) OVER (
        ORDER BY month 
        ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING
    ), 2) as deviation_from_baseline,
    CASE 
        WHEN ABS(rto_rate - AVG(rto_rate) OVER (ORDER BY month ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING)) > 2.0 
        THEN 'Significant Deviation (>2%)' 
        ELSE 'Normal Variance' 
    END as variance_flag
FROM monthly_rto
ORDER BY month;

-- Q6: First-order RTO rate (new customers) vs. RTO rate for repeat customers
SELECT 
    CASE 
        WHEN customer_prior_orders_count = 0 THEN '1. New Customer (First Order)'
        WHEN customer_prior_orders_count BETWEEN 1 AND 2 THEN '2. Repeat Customer (2nd-3rd Order)'
        ELSE '3. Tenured Customer (4th+ Order)'
    END as customer_segment,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;

-- Q7: Outlier sellers with RTO > 1.5x category average (shipped_count >= 15)
WITH category_stats AS (
    SELECT 
        category,
        CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as cat_avg_rto_rate
    FROM order_analysis_view
    WHERE status IN ('Delivered', 'RTO')
    GROUP BY category
),
seller_stats AS (
    SELECT 
        seller_id,
        category,
        COUNT(CASE WHEN status = 'RTO' THEN 1 END) as seller_rto_count,
        COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as seller_shipped_count,
        CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as seller_rto_rate
    FROM order_analysis_view
    WHERE status IN ('Delivered', 'RTO')
    GROUP BY seller_id, category
)
SELECT 
    s.seller_id,
    s.category,
    s.seller_rto_count,
    s.seller_shipped_count,
    ROUND(s.seller_rto_rate * 100, 2) as seller_rto_rate_pct,
    ROUND(c.cat_avg_rto_rate * 100, 2) as cat_avg_rto_rate_pct,
    ROUND(s.seller_rto_rate / c.cat_avg_rto_rate, 2) as ratio_to_avg
FROM seller_stats s
JOIN category_stats c ON s.category = c.category
WHERE s.seller_shipped_count >= 15 
  AND s.seller_rto_rate > 1.5 * c.cat_avg_rto_rate
ORDER BY ratio_to_avg DESC
LIMIT 15;

-- Q8: Reverse logistics cost by category and city tier
SELECT 
    category,
    city_tier,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    ROUND(SUM(reverse_logistics_cost), 2) as total_reverse_cost,
    ROUND(AVG(reverse_logistics_cost), 2) as avg_cost_per_rto
FROM order_analysis_view
WHERE status = 'RTO'
GROUP BY 1, 2
ORDER BY total_reverse_cost DESC;

-- Q9: RTO rate by courier partner
SELECT 
    courier_partner,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct,
    ROUND(SUM(reverse_logistics_cost), 2) as total_reverse_cost
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY rto_rate_pct DESC;

-- Q10: SLA breach rate and correlation with RTO
SELECT 
    courier_partner,
    COUNT(CASE WHEN status = 'Delivered' AND actual_delivery_date > promised_delivery_date THEN 1 END) as sla_breaches,
    COUNT(CASE WHEN status = 'Delivered' THEN 1 END) as total_delivered,
    ROUND(CAST(COUNT(CASE WHEN status = 'Delivered' AND actual_delivery_date > promised_delivery_date THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status = 'Delivered' THEN 1 END) * 100, 2) as delivered_sla_breach_rate_pct,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as overall_rto_rate_pct
FROM order_analysis_view
GROUP BY 1;

-- Q11: RTO rate by order value bucket (low/medium/high)
SELECT 
    CASE 
        WHEN order_value < 500 THEN '1. Low (<500)'
        WHEN order_value BETWEEN 500 AND 1500 THEN '2. Medium (500-1500)'
        ELSE '3. High (>1500)'
    END as order_value_bucket,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;

-- Q12: Top reason-code breakdown for RTO by category
SELECT 
    category,
    rto_reason_code,
    COUNT(*) as reason_count,
    ROUND(CAST(COUNT(*) AS FLOAT) / SUM(COUNT(*)) OVER(PARTITION BY category) * 100, 2) as pct_of_category_rto
FROM order_analysis_view
WHERE status = 'RTO' AND rto_reason_code IS NOT NULL
GROUP BY category, rto_reason_code
ORDER BY category, reason_count DESC;

-- Q13: Revenue loss waterfall
SELECT 
    SUM(order_value) as gross_order_value,
    SUM(CASE WHEN status = 'RTO' THEN order_value ELSE 0 END) as rto_affected_value,
    SUM(CASE WHEN status = 'Delivered' THEN order_value ELSE 0 END) as net_realized_revenue,
    SUM(reverse_logistics_cost) as total_reverse_logistics_cost,
    SUM(CASE WHEN status = 'Delivered' THEN order_value ELSE 0 END) - SUM(reverse_logistics_cost) as net_financial_impact
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO');

-- Q14: Repeat-RTO rate (risk memory cohort check)
SELECT 
    CASE 
        WHEN customer_prior_rto_count = 0 THEN '0. No Prior RTOs'
        WHEN customer_prior_rto_count = 1 THEN '1. One Prior RTO'
        ELSE '2. Multiple Prior RTOs (2+)'
    END as prior_rto_history,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;

-- Q15: Weekday vs. weekend dispatch RTO rate
SELECT 
    CASE 
        WHEN strftime('%w', dispatch_date) IN ('0', '6') THEN 'Weekend Dispatch'
        ELSE 'Weekday Dispatch'
    END as dispatch_day_type,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO') AND dispatch_date IS NOT NULL
GROUP BY 1;

-- Q16: RTO rate trend by seller onboarding cohorts vs tenured
SELECT 
    CASE 
        WHEN seller_onboarding_date >= '2024-07-01' THEN 'Cohort 3 (H2 2024+)'
        WHEN seller_onboarding_date >= '2024-01-01' AND seller_onboarding_date < '2024-07-01' THEN 'Cohort 2 (H1 2024)'
        WHEN seller_onboarding_date >= '2023-07-01' AND seller_onboarding_date < '2024-01-01' THEN 'Cohort 1 (H2 2023)'
        ELSE 'Tenured (Pre-July 2023)'
    END as seller_cohort,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;

-- Q17: Pareto check: % of total reverse-logistics cost in top 10% of pincodes
WITH pincode_costs AS (
    SELECT 
        pincode,
        SUM(reverse_logistics_cost) as pincode_cost,
        ROW_NUMBER() OVER (ORDER BY SUM(reverse_logistics_cost) DESC) as row_num,
        COUNT(*) OVER () as total_pincodes
    FROM order_analysis_view
    WHERE status = 'RTO'
    GROUP BY pincode
),
pincode_shares AS (
    SELECT 
        pincode,
        pincode_cost,
        row_num,
        total_pincodes,
        CAST(row_num AS FLOAT) / total_pincodes as rank_pct,
        SUM(pincode_cost) OVER () as grand_total_cost
    FROM pincode_costs
)
SELECT 
    COUNT(pincode) as pincodes_count,
    ROUND(SUM(pincode_cost), 2) as top_pincodes_cost,
    ROUND(grand_total_cost, 2) as total_rto_cost,
    ROUND(SUM(pincode_cost) / grand_total_cost * 100, 2) as cost_share_pct
FROM pincode_shares
WHERE rank_pct <= 0.10;

-- Q18: Feasibility check: prepaid forced for new customers in top 20 high-RTO pincodes
WITH top_20_rto_pincodes AS (
    SELECT 
        pincode
    FROM order_analysis_view
    WHERE status IN ('Delivered', 'RTO')
    GROUP BY pincode
    HAVING COUNT(*) >= 20
    ORDER BY CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(*) DESC
    LIMIT 20
),
total_orders_stats AS (
    SELECT COUNT(*) as grand_total_orders FROM order_analysis_view
)
SELECT 
    COUNT(*) as affected_orders_count,
    (SELECT grand_total_orders FROM total_orders_stats) as total_platform_orders,
    ROUND(CAST(COUNT(*) AS FLOAT) / (SELECT grand_total_orders FROM total_orders_stats) * 100, 2) as affected_volume_pct
FROM order_analysis_view
WHERE pincode IN (SELECT pincode FROM top_20_rto_pincodes)
  AND customer_prior_orders_count = 0
  AND payment_mode = 'COD';

-- Q19: Correlation between customer support tickets prior to delivery and RTO
SELECT 
    support_tickets_prior_to_delivery as support_tickets_count,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;

-- Q20: Quarter-over-quarter (QoQ) RTO rate comparison between pilot and control cities
WITH quarterly_rto AS (
    SELECT 
        CASE WHEN has_intervention = 1 THEN '1. Pilot Cities' ELSE '2. Control Cities' END as city_group,
        CASE 
            WHEN order_date BETWEEN '2025-07-01' AND '2025-09-30' THEN '2025-Q3'
            WHEN order_date BETWEEN '2025-10-01' AND '2025-12-31' THEN '2025-Q4'
            WHEN order_date BETWEEN '2026-01-01' AND '2026-03-31' THEN '2026-Q1'
            WHEN order_date BETWEEN '2026-04-01' AND '2026-06-30' THEN '2026-Q2'
            ELSE 'Other'
        END as quarter,
        COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
        COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count
    FROM order_analysis_view
    WHERE quarter != 'Other' AND status IN ('Delivered', 'RTO')
    GROUP BY 1, 2
)
SELECT 
    city_group,
    quarter,
    rto_count,
    shipped_count,
    ROUND(CAST(rto_count AS FLOAT) / shipped_count * 100, 2) as rto_rate_pct
FROM quarterly_rto
ORDER BY city_group, quarter;
