-- =====================================================
-- Marketing Campaign Analytics - Views & Indexes
-- =====================================================
-- Executed after the cleaned dataset is loaded into the
-- `customers` table. Creates reusable analytical views.

CREATE INDEX IF NOT EXISTS idx_customers_segment ON customers (RFM_Segment);
CREATE INDEX IF NOT EXISTS idx_customers_income  ON customers (IncomeSegment);
CREATE INDEX IF NOT EXISTS idx_customers_age     ON customers (AgeGroup);

-- Channel-level revenue view (long format for BI tools)
DROP VIEW IF EXISTS v_channel_purchases;
CREATE VIEW v_channel_purchases AS
SELECT ID, 'Web'     AS channel, NumWebPurchases     AS purchases FROM customers
UNION ALL
SELECT ID, 'Catalog' AS channel, NumCatalogPurchases AS purchases FROM customers
UNION ALL
SELECT ID, 'Store'   AS channel, NumStorePurchases   AS purchases FROM customers;

-- Product-category spend view (long format)
DROP VIEW IF EXISTS v_product_spend;
CREATE VIEW v_product_spend AS
SELECT ID, 'Wines'  AS category, MntWines         AS spend FROM customers
UNION ALL
SELECT ID, 'Meat'   AS category, MntMeatProducts  AS spend FROM customers
UNION ALL
SELECT ID, 'Gold'   AS category, MntGoldProds     AS spend FROM customers
UNION ALL
SELECT ID, 'Fish'   AS category, MntFishProducts  AS spend FROM customers
UNION ALL
SELECT ID, 'Sweets' AS category, MntSweetProducts AS spend FROM customers
UNION ALL
SELECT ID, 'Fruits' AS category, MntFruits        AS spend FROM customers;

-- Campaign acceptance view (long format)
DROP VIEW IF EXISTS v_campaign_acceptance;
CREATE VIEW v_campaign_acceptance AS
SELECT ID, 'Campaign 1' AS campaign, AcceptedCmp1 AS accepted FROM customers
UNION ALL
SELECT ID, 'Campaign 2' AS campaign, AcceptedCmp2 AS accepted FROM customers
UNION ALL
SELECT ID, 'Campaign 3' AS campaign, AcceptedCmp3 AS accepted FROM customers
UNION ALL
SELECT ID, 'Campaign 4' AS campaign, AcceptedCmp4 AS accepted FROM customers
UNION ALL
SELECT ID, 'Campaign 5' AS campaign, AcceptedCmp5 AS accepted FROM customers
UNION ALL
SELECT ID, 'Last Campaign' AS campaign, Response AS accepted FROM customers;
