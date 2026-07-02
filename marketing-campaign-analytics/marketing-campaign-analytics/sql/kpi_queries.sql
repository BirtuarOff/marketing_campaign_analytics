-- =====================================================
-- Marketing Campaign Analytics - KPI Queries
-- =====================================================
-- Each query is delimited by a `-- name:` header and is
-- executed by src/kpis.py via iter_named_queries().

-- name: overall_kpis
SELECT
    COUNT(*)                                        AS total_customers,
    ROUND(AVG(Income), 2)                           AS avg_income,
    ROUND(SUM(TotalSpend), 2)                       AS total_revenue,
    ROUND(AVG(TotalSpend), 2)                       AS avg_revenue_per_customer,
    ROUND(AVG(AvgOrderValue), 2)                    AS avg_order_value,
    ROUND(100.0 * AVG(Response), 2)                 AS last_campaign_response_rate_pct,
    ROUND(100.0 * AVG(AcceptedAnyCmp), 2)           AS any_campaign_acceptance_pct,
    ROUND(100.0 * AVG(Complain), 2)                 AS complaint_rate_pct,
    ROUND(AVG(Recency), 1)                          AS avg_recency_days,
    ROUND(AVG(TenureDays), 0)                       AS avg_tenure_days
FROM customers;

-- name: campaign_performance
SELECT
    campaign,
    SUM(accepted)                                   AS acceptances,
    COUNT(*)                                        AS audience,
    ROUND(100.0 * AVG(accepted), 2)                 AS acceptance_rate_pct
FROM v_campaign_acceptance
GROUP BY campaign
ORDER BY campaign;

-- name: channel_performance
SELECT
    channel,
    SUM(purchases)                                  AS total_purchases,
    ROUND(AVG(purchases), 2)                        AS avg_purchases_per_customer,
    ROUND(100.0 * SUM(purchases) /
        (SELECT SUM(purchases) FROM v_channel_purchases), 2) AS share_pct
FROM v_channel_purchases
GROUP BY channel
ORDER BY total_purchases DESC;

-- name: product_revenue
SELECT
    category,
    SUM(spend)                                      AS revenue,
    ROUND(AVG(spend), 2)                            AS avg_spend_per_customer,
    ROUND(100.0 * SUM(spend) /
        (SELECT SUM(spend) FROM v_product_spend), 2) AS share_pct
FROM v_product_spend
GROUP BY category
ORDER BY revenue DESC;

-- name: rfm_segment_summary
SELECT
    RFM_Segment                                     AS segment,
    COUNT(*)                                        AS customers,
    ROUND(AVG(TotalSpend), 2)                       AS avg_spend,
    ROUND(SUM(TotalSpend), 2)                       AS total_revenue,
    ROUND(100.0 * AVG(Response), 2)                 AS response_rate_pct,
    ROUND(AVG(Income), 0)                           AS avg_income,
    ROUND(AVG(Recency), 1)                          AS avg_recency_days
FROM customers
GROUP BY RFM_Segment
ORDER BY total_revenue DESC;

-- name: income_segment_summary
SELECT
    IncomeSegment                                   AS income_segment,
    COUNT(*)                                        AS customers,
    ROUND(AVG(TotalSpend), 2)                       AS avg_spend,
    ROUND(100.0 * AVG(Response), 2)                 AS response_rate_pct,
    ROUND(AVG(NumDealsPurchases), 2)                AS avg_deal_purchases
FROM customers
GROUP BY IncomeSegment
ORDER BY avg_spend DESC;

-- name: age_group_summary
SELECT
    AgeGroup                                        AS age_group,
    COUNT(*)                                        AS customers,
    ROUND(AVG(TotalSpend), 2)                       AS avg_spend,
    ROUND(100.0 * AVG(Response), 2)                 AS response_rate_pct,
    ROUND(AVG(NumWebPurchases), 2)                  AS avg_web_purchases,
    ROUND(AVG(NumStorePurchases), 2)                AS avg_store_purchases
FROM customers
GROUP BY AgeGroup
ORDER BY age_group;

-- name: top_customers
SELECT
    ID,
    Age,
    Education,
    Marital_Status,
    Income,
    TotalSpend,
    TotalPurchases,
    RFM_Segment
FROM customers
ORDER BY TotalSpend DESC
LIMIT 10;

-- name: children_impact
SELECT
    Children                                        AS children,
    COUNT(*)                                        AS customers,
    ROUND(AVG(TotalSpend), 2)                       AS avg_spend,
    ROUND(100.0 * AVG(Response), 2)                 AS response_rate_pct,
    ROUND(AVG(NumDealsPurchases), 2)                AS avg_deal_purchases
FROM customers
GROUP BY Children
ORDER BY Children;
