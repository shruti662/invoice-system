/* ============================================================================
   Reporting layer (star schema) consumed by Power BI.
     rpt.dim_client         one row per client company
     rpt.dim_date           calendar table covering all invoice dates
     rpt.fact_invoice_line  one row per invoice line (grain: description_ID)
     rpt.vw_monthly_revenue monthly aggregate used for quick checks in SSMS
   Soft-deleted rows (IsDeleted = 1) are excluded everywhere.
   ========================================================================== */
USE [invoice_system];
GO
IF SCHEMA_ID('rpt') IS NULL EXEC('CREATE SCHEMA rpt');
GO

CREATE OR ALTER VIEW rpt.dim_client AS
SELECT  c.company_ID,
        c.company_name,
        a.city,
        a.state,
        a.country,
        CAST(c.created_date AS DATE) AS client_since
FROM    dbo.company_details c
LEFT JOIN dbo.company_address a ON a.company_ID = c.company_ID
WHERE   ISNULL(c.IsDeleted, 0) = 0;
GO

CREATE OR ALTER VIEW rpt.dim_date AS
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MIN(invoice_date)), 1, 1)  AS d0,
           DATEFROMPARTS(YEAR(MAX(invoice_date)), 12, 31) AS d1
    FROM   dbo.work_order_details
),
n AS (   -- up to 10,000 days without a recursive CTE
    SELECT TOP (10000) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS i
    FROM sys.all_objects a CROSS JOIN sys.all_objects b
)
SELECT  d.[date],
        YEAR(d.[date])                         AS [year],
        DATEPART(QUARTER, d.[date])            AS [quarter],
        MONTH(d.[date])                        AS month_no,
        LEFT(DATENAME(MONTH, d.[date]), 3)     AS month_name,
        DATEFROMPARTS(YEAR(d.[date]), MONTH(d.[date]), 1) AS month_start,
        CASE WHEN DATEPART(WEEKDAY, d.[date]) IN (1, 7) THEN 0 ELSE 1 END AS is_weekday
FROM    bounds
CROSS APPLY (SELECT DATEADD(DAY, n.i, bounds.d0) AS [date] FROM n
             WHERE n.i <= DATEDIFF(DAY, bounds.d0, bounds.d1)) d;
GO

CREATE OR ALTER VIEW rpt.fact_invoice_line AS
SELECT  l.description_ID,
        h.work_ID                 AS invoice_ID,
        h.invoice_no,
        h.company_ID,
        h.invoice_date,
        h.due_date,
        h.payment_date,
        h.status,
        l.Description             AS service_line,
        l.Quantity                AS quantity,
        l.UnitPrice               AS unit_price,
        l.TotalPrice              AS net_amount,
        l.percentage_value        AS gst_rate,
        l.tax_amount,
        l.total_amount            AS gross_amount,
        DATEDIFF(DAY, h.invoice_date, h.payment_date) AS days_to_pay
FROM    dbo.description_details l
JOIN    dbo.work_order_details  h ON h.work_ID = l.invoiceId
WHERE   l.IsDeleted = 0 AND h.IsDeleted = 0;
GO

CREATE OR ALTER VIEW rpt.vw_monthly_revenue AS
SELECT  DATEFROMPARTS(YEAR(invoice_date), MONTH(invoice_date), 1) AS month_start,
        COUNT(DISTINCT invoice_ID) AS invoices,
        SUM(net_amount)            AS net_revenue,
        SUM(tax_amount)            AS gst_collected,
        SUM(gross_amount)          AS gross_revenue
FROM    rpt.fact_invoice_line
GROUP BY DATEFROMPARTS(YEAR(invoice_date), MONTH(invoice_date), 1);
GO
