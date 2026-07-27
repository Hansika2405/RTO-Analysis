# SQL Business Query Results

This document contains the output of the SQL business queries executed against the SQLite analytical database.

## Q1: Overall RTO rate monthly trend (last 12 months)

### SQL Code

```sql
SELECT 
    strftime('%Y-%m', order_date) as month,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;
```

### Query Results

| month | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| 2025-07 | 423 | 823 | 51.4 |
| 2025-08 | 462 | 987 | 46.81 |
| 2025-09 | 436 | 902 | 48.34 |
| 2025-10 | 470 | 974 | 48.25 |
| 2025-11 | 489 | 1000 | 48.9 |
| 2025-12 | 467 | 982 | 47.56 |
| 2026-01 | 444 | 972 | 45.68 |
| 2026-02 | 430 | 922 | 46.64 |
| 2026-03 | 412 | 982 | 41.96 |
| 2026-04 | 467 | 970 | 48.14 |
| 2026-05 | 469 | 983 | 47.71 |
| 2026-06 | 437 | 939 | 46.54 |
| 2026-07 | 49 | 102 | 48.04 |


---

## Q2: RTO rate by payment mode (COD vs. prepaid)

### SQL Code

```sql
SELECT 
    payment_mode,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1;
```

### Query Results

| payment_mode | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| COD | 4449 | 7264 | 61.25 |
| Prepaid | 1006 | 4274 | 23.54 |


---

## Q3A: RTO rate by city tier

### SQL Code

```sql
SELECT 
    city_tier,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1;
```

### Query Results

| city_tier | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| Tier 1 | 1852 | 4624 | 40.05 |
| Tier 2 | 1828 | 3897 | 46.91 |
| Tier 3 | 1775 | 3017 | 58.83 |


---

## Q3B: RTO rate by top 20 pincodes

### SQL Code

```sql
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
```

### Query Results

| pincode | customer_city | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- | --- |
| 300559 | Pune | 83 | 192 | 43.23 |
| 300529 | Pune | 94 | 183 | 51.37 |
| 300384 | Jaipur | 85 | 180 | 47.22 |
| 300665 | Ranchi | 105 | 174 | 60.34 |
| 300325 | Pune | 87 | 172 | 50.58 |
| 300881 | Lucknow | 76 | 171 | 44.44 |
| 500674 | Hyderabad | 82 | 171 | 47.95 |
| 300227 | Bhopal | 103 | 170 | 60.59 |
| 500338 | Hyderabad | 72 | 170 | 42.35 |
| 600132 | Chennai | 55 | 170 | 32.35 |
| 300204 | Lucknow | 72 | 169 | 42.6 |
| 300320 | Lucknow | 82 | 168 | 48.81 |
| 300448 | Jaipur | 82 | 168 | 48.81 |
| 560658 | Bengaluru | 60 | 168 | 35.71 |
| 700833 | Kolkata | 74 | 168 | 44.05 |
| 300570 | Bhopal | 97 | 167 | 58.08 |
| 300925 | Ahmedabad | 75 | 166 | 45.18 |
| 700765 | Kolkata | 71 | 166 | 42.77 |
| 300703 | Pune | 77 | 164 | 46.95 |
| 300926 | Patna | 92 | 164 | 56.1 |


---

## Q4: RTO rate by category and outlier check

### SQL Code

```sql
SELECT 
    category,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY rto_rate_pct DESC;
```

### Query Results

| category | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| Footwear | 822 | 1462 | 56.22 |
| Apparel & Fashion | 623 | 1124 | 55.43 |
| Toys & Baby Products | 809 | 1738 | 46.55 |
| Kitchenware | 922 | 2031 | 45.4 |
| Electronics | 797 | 1761 | 45.26 |
| Beauty & Personal Care | 594 | 1320 | 45.0 |
| Home Decor | 561 | 1271 | 44.14 |
| Sports & Fitness | 327 | 831 | 39.35 |


---

## Q5: Is there a statistically meaningful MoM change vs. rolling 3-month baseline?

### SQL Code

```sql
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
```

### Query Results

| month | monthly_rto_rate | rolling_3m_baseline | deviation_from_baseline | variance_flag |
| --- | --- | --- | --- | --- |
| 2025-07 | 51.4 | nan | nan | Normal Variance |
| 2025-08 | 46.81 | 51.4 | -4.59 | Significant Deviation (>2%) |
| 2025-09 | 48.34 | 49.1 | -0.77 | Normal Variance |
| 2025-10 | 48.25 | 48.85 | -0.59 | Normal Variance |
| 2025-11 | 48.9 | 47.8 | 1.1 | Normal Variance |
| 2025-12 | 47.56 | 48.5 | -0.94 | Normal Variance |
| 2026-01 | 45.68 | 48.24 | -2.56 | Significant Deviation (>2%) |
| 2026-02 | 46.64 | 47.38 | -0.74 | Normal Variance |
| 2026-03 | 41.96 | 46.62 | -4.67 | Significant Deviation (>2%) |
| 2026-04 | 48.14 | 44.76 | 3.39 | Significant Deviation (>2%) |
| 2026-05 | 47.71 | 45.58 | 2.13 | Significant Deviation (>2%) |
| 2026-06 | 46.54 | 45.94 | 0.6 | Normal Variance |
| 2026-07 | 48.04 | 47.46 | 0.57 | Normal Variance |


---

## Q6: First-order RTO rate (new customers) vs. RTO rate for repeat customers

### SQL Code

```sql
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
```

### Query Results

| customer_segment | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| 1. New Customer (First Order) | 1743 | 3313 | 52.61 |
| 2. Repeat Customer (2nd-3rd Order) | 1780 | 4031 | 44.16 |
| 3. Tenured Customer (4th+ Order) | 1932 | 4194 | 46.07 |


---

## Q7: Outlier sellers with RTO > 1.5x category average (shipped_count >= 15)

### SQL Code

```sql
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
```

### Query Results

*No data returned.*


---

## Q8: Reverse logistics cost by category and city tier

### SQL Code

```sql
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
```

### Query Results

| category | city_tier | rto_count | total_reverse_cost | avg_cost_per_rto |
| --- | --- | --- | --- | --- |
| Electronics | Tier 3 | 271 | 81191.6 | 299.6 |
| Electronics | Tier 2 | 269 | 64667.6 | 240.4 |
| Home Decor | Tier 3 | 176 | 52729.6 | 299.6 |
| Kitchenware | Tier 3 | 276 | 51681.0 | 187.25 |
| Kitchenware | Tier 2 | 333 | 50033.25 | 150.25 |
| Footwear | Tier 3 | 267 | 49995.75 | 187.25 |
| Toys & Baby Products | Tier 3 | 263 | 49246.75 | 187.25 |
| Home Decor | Tier 2 | 195 | 46878.0 | 240.4 |
| Electronics | Tier 1 | 257 | 46568.4 | 181.2 |
| Footwear | Tier 2 | 277 | 41619.25 | 150.25 |
| Toys & Baby Products | Tier 2 | 258 | 38764.5 | 150.25 |
| Apparel & Fashion | Tier 3 | 201 | 37637.25 | 187.25 |
| Beauty & Personal Care | Tier 3 | 198 | 37075.5 | 187.25 |
| Sports & Fitness | Tier 3 | 123 | 36850.8 | 299.6 |
| Kitchenware | Tier 1 | 313 | 35447.25 | 113.25 |
| Home Decor | Tier 1 | 190 | 34428.0 | 181.2 |
| Toys & Baby Products | Tier 1 | 288 | 32616.0 | 113.25 |
| Footwear | Tier 1 | 278 | 31483.5 | 113.25 |
| Apparel & Fashion | Tier 2 | 196 | 29449.0 | 150.25 |
| Beauty & Personal Care | Tier 2 | 190 | 28547.5 | 150.25 |
| Sports & Fitness | Tier 2 | 110 | 26444.0 | 240.4 |
| Apparel & Fashion | Tier 1 | 226 | 25594.5 | 113.25 |
| Beauty & Personal Care | Tier 1 | 206 | 23329.5 | 113.25 |
| Sports & Fitness | Tier 1 | 94 | 17032.8 | 181.2 |


---

## Q9: RTO rate by courier partner

### SQL Code

```sql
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
```

### Query Results

| courier_partner | rto_count | shipped_count | rto_rate_pct | total_reverse_cost |
| --- | --- | --- | --- | --- |
| RapidDelivery | 1592 | 2924 | 54.45 | 283787.3 |
| SwiftShip | 1280 | 2827 | 45.28 | 227709.9 |
| SpeedyCargo | 1306 | 2913 | 44.83 | 233236.5 |
| Express物流 | 1277 | 2874 | 44.43 | 224577.6 |


---

## Q10: SLA breach rate and correlation with RTO

### SQL Code

```sql
SELECT 
    courier_partner,
    COUNT(CASE WHEN status = 'Delivered' AND actual_delivery_date > promised_delivery_date THEN 1 END) as sla_breaches,
    COUNT(CASE WHEN status = 'Delivered' THEN 1 END) as total_delivered,
    ROUND(CAST(COUNT(CASE WHEN status = 'Delivered' AND actual_delivery_date > promised_delivery_date THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status = 'Delivered' THEN 1 END) * 100, 2) as delivered_sla_breach_rate_pct,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as overall_rto_rate_pct
FROM order_analysis_view
GROUP BY 1;
```

### Query Results

| courier_partner | sla_breaches | total_delivered | delivered_sla_breach_rate_pct | overall_rto_rate_pct |
| --- | --- | --- | --- | --- |
| Express物流 | 129 | 1597 | 8.08 | 44.43 |
| RapidDelivery | 158 | 1332 | 11.86 | 54.45 |
| SpeedyCargo | 119 | 1607 | 7.41 | 44.83 |
| SwiftShip | 102 | 1547 | 6.59 | 45.28 |


---

## Q11: RTO rate by order value bucket (low/medium/high)

### SQL Code

```sql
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
```

### Query Results

| order_value_bucket | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| 1. Low (<500) | 582 | 1323 | 43.99 |
| 2. Medium (500-1500) | 2717 | 5715 | 47.54 |
| 3. High (>1500) | 2156 | 4500 | 47.91 |


---

## Q12: Top reason-code breakdown for RTO by category

### SQL Code

```sql
SELECT 
    category,
    rto_reason_code,
    COUNT(*) as reason_count,
    ROUND(CAST(COUNT(*) AS FLOAT) / SUM(COUNT(*)) OVER(PARTITION BY category) * 100, 2) as pct_of_category_rto
FROM order_analysis_view
WHERE status = 'RTO' AND rto_reason_code IS NOT NULL
GROUP BY category, rto_reason_code
ORDER BY category, reason_count DESC;
```

### Query Results

| category | rto_reason_code | reason_count | pct_of_category_rto |
| --- | --- | --- | --- |
| Apparel & Fashion | CUST_REFUSED | 298 | 47.83 |
| Apparel & Fashion | DAMAGED | 99 | 15.89 |
| Apparel & Fashion | WRONG_ITEM | 90 | 14.45 |
| Apparel & Fashion | UNREACHABLE | 74 | 11.88 |
| Apparel & Fashion | ADDRESS_ISSUE | 62 | 9.95 |
| Beauty & Personal Care | WRONG_ITEM | 160 | 26.94 |
| Beauty & Personal Care | DAMAGED | 121 | 20.37 |
| Beauty & Personal Care | CUST_REFUSED | 114 | 19.19 |
| Beauty & Personal Care | UNREACHABLE | 100 | 16.84 |
| Beauty & Personal Care | ADDRESS_ISSUE | 99 | 16.67 |
| Electronics | WRONG_ITEM | 179 | 22.46 |
| Electronics | DAMAGED | 174 | 21.83 |
| Electronics | ADDRESS_ISSUE | 167 | 20.95 |
| Electronics | UNREACHABLE | 152 | 19.07 |
| Electronics | CUST_REFUSED | 125 | 15.68 |
| Footwear | CUST_REFUSED | 398 | 48.42 |
| Footwear | DAMAGED | 130 | 15.82 |
| Footwear | WRONG_ITEM | 124 | 15.09 |
| Footwear | UNREACHABLE | 94 | 11.44 |
| Footwear | ADDRESS_ISSUE | 76 | 9.25 |
| Home Decor | DAMAGED | 152 | 27.09 |
| Home Decor | WRONG_ITEM | 129 | 22.99 |
| Home Decor | ADDRESS_ISSUE | 99 | 17.65 |
| Home Decor | CUST_REFUSED | 98 | 17.47 |
| Home Decor | UNREACHABLE | 83 | 14.8 |
| Kitchenware | WRONG_ITEM | 221 | 23.97 |
| Kitchenware | DAMAGED | 208 | 22.56 |
| Kitchenware | ADDRESS_ISSUE | 168 | 18.22 |
| Kitchenware | CUST_REFUSED | 167 | 18.11 |
| Kitchenware | UNREACHABLE | 158 | 17.14 |
| Sports & Fitness | CUST_REFUSED | 69 | 21.1 |
| Sports & Fitness | WRONG_ITEM | 69 | 21.1 |
| Sports & Fitness | ADDRESS_ISSUE | 65 | 19.88 |
| Sports & Fitness | UNREACHABLE | 65 | 19.88 |
| Sports & Fitness | DAMAGED | 59 | 18.04 |
| Toys & Baby Products | DAMAGED | 192 | 23.73 |
| Toys & Baby Products | WRONG_ITEM | 190 | 23.49 |
| Toys & Baby Products | UNREACHABLE | 153 | 18.91 |
| Toys & Baby Products | ADDRESS_ISSUE | 142 | 17.55 |
| Toys & Baby Products | CUST_REFUSED | 132 | 16.32 |


---

## Q13: Revenue loss waterfall

### SQL Code

```sql
SELECT 
    SUM(order_value) as gross_order_value,
    SUM(CASE WHEN status = 'RTO' THEN order_value ELSE 0 END) as rto_affected_value,
    SUM(CASE WHEN status = 'Delivered' THEN order_value ELSE 0 END) as net_realized_revenue,
    SUM(reverse_logistics_cost) as total_reverse_logistics_cost,
    SUM(CASE WHEN status = 'Delivered' THEN order_value ELSE 0 END) - SUM(reverse_logistics_cost) as net_financial_impact
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO');
```

### Query Results

| gross_order_value | rto_affected_value | net_realized_revenue | total_reverse_logistics_cost | net_financial_impact |
| --- | --- | --- | --- | --- |
| 26748411.02 | 12657208.21 | 14091202.81 | 969311.3 | 13121891.51 |


---

## Q14: Repeat-RTO rate (risk memory cohort check)

### SQL Code

```sql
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
```

### Query Results

| prior_rto_history | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| 0. No Prior RTOs | 3652 | 8514 | 42.89 |
| 1. One Prior RTO | 1183 | 2033 | 58.19 |
| 2. Multiple Prior RTOs (2+) | 620 | 991 | 62.56 |


---

## Q15: Weekday vs. weekend dispatch RTO rate

### SQL Code

```sql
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
```

### Query Results

| dispatch_day_type | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| Weekday Dispatch | 3718 | 8158 | 45.57 |
| Weekend Dispatch | 1737 | 3380 | 51.39 |


---

## Q16: RTO rate trend by seller onboarding cohorts vs tenured

### SQL Code

```sql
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
```

### Query Results

| seller_cohort | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| Cohort 1 (H2 2023) | 1946 | 4130 | 47.12 |
| Cohort 2 (H1 2024) | 2127 | 4434 | 47.97 |
| Cohort 3 (H2 2024+) | 1382 | 2974 | 46.47 |


---

## Q17: Pareto check: % of total reverse-logistics cost in top 10% of pincodes

### SQL Code

```sql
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
```

### Query Results

| pincodes_count | top_pincodes_cost | total_rto_cost | cost_share_pct |
| --- | --- | --- | --- |
| 7.0 | 158182.55 | 969311.3 | 16.32 |


---

## Q18: Feasibility check: prepaid forced for new customers in top 20 high-RTO pincodes

### SQL Code

```sql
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
```

### Query Results

| affected_orders_count | total_platform_orders | affected_volume_pct |
| --- | --- | --- |
| 773.0 | 12000.0 | 6.44 |


---

## Q19: Correlation between customer support tickets prior to delivery and RTO

### SQL Code

```sql
SELECT 
    support_tickets_prior_to_delivery as support_tickets_count,
    COUNT(CASE WHEN status = 'RTO' THEN 1 END) as rto_count,
    COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) as shipped_count,
    ROUND(CAST(COUNT(CASE WHEN status = 'RTO' THEN 1 END) AS FLOAT) / COUNT(CASE WHEN status IN ('Delivered', 'RTO') THEN 1 END) * 100, 2) as rto_rate_pct
FROM order_analysis_view
WHERE status IN ('Delivered', 'RTO')
GROUP BY 1
ORDER BY 1;
```

### Query Results

| support_tickets_count | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- |
| 0.0 | 4700.0 | 10472.0 | 44.88 |
| 1.0 | 228.0 | 351.0 | 64.96 |
| 2.0 | 271.0 | 391.0 | 69.31 |
| 3.0 | 256.0 | 324.0 | 79.01 |


---

## Q20: Quarter-over-quarter (QoQ) RTO rate comparison between pilot and control cities

### SQL Code

```sql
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
```

### Query Results

| city_group | quarter | rto_count | shipped_count | rto_rate_pct |
| --- | --- | --- | --- | --- |
| 1. Pilot Cities | 2025-Q3 | 346 | 570 | 60.7 |
| 1. Pilot Cities | 2025-Q4 | 337 | 593 | 56.83 |
| 1. Pilot Cities | 2026-Q1 | 256 | 582 | 43.99 |
| 1. Pilot Cities | 2026-Q2 | 261 | 597 | 43.72 |
| 2. Control Cities | 2025-Q3 | 975 | 2142 | 45.52 |
| 2. Control Cities | 2025-Q4 | 1089 | 2363 | 46.09 |
| 2. Control Cities | 2026-Q1 | 1030 | 2294 | 44.9 |
| 2. Control Cities | 2026-Q2 | 1112 | 2295 | 48.45 |


---
