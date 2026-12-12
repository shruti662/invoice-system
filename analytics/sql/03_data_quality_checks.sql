/* Data-quality checks run before each Power BI refresh. Every query should return 0. */
USE [invoice_system];
GO
-- 1. Line totals must equal quantity * unit price
SELECT COUNT(*) AS bad_line_totals FROM dbo.description_details
WHERE  ABS(TotalPrice - Quantity * UnitPrice) > 0.01;

-- 2. Gross = net + tax
SELECT COUNT(*) AS bad_gross_totals FROM dbo.description_details
WHERE  ABS(total_amount - (TotalPrice + tax_amount)) > 0.01;

-- 3. Paid invoices need a payment date on/after the invoice date
SELECT COUNT(*) AS bad_payment_dates FROM dbo.work_order_details
WHERE  status = 'Paid' AND (payment_date IS NULL OR payment_date < invoice_date);

-- 4. Invoices without any line items
SELECT COUNT(*) AS empty_invoices FROM dbo.work_order_details h
WHERE  NOT EXISTS (SELECT 1 FROM dbo.description_details l WHERE l.invoiceId = h.work_ID);

-- 5. Orphan invoices (client missing or soft-deleted)
SELECT COUNT(*) AS orphan_invoices FROM dbo.work_order_details h
LEFT JOIN dbo.company_details c ON c.company_ID = h.company_ID
WHERE  c.company_ID IS NULL OR c.IsDeleted = 1;
GO
