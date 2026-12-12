/* ============================================================================
   Invoice header and line tables used by the reporting layer.
   Columns follow the EF Core entities work_order_details and description_details.
   Run after invoicescript.txt on the invoice_system database.
   ========================================================================== */
USE [invoice_system];
GO

IF OBJECT_ID('dbo.work_order_details', 'U') IS NULL
CREATE TABLE dbo.work_order_details (
    work_ID        INT           NOT NULL PRIMARY KEY,
    invoice_no     VARCHAR(20)   NOT NULL UNIQUE,
    company_ID     INT           NOT NULL REFERENCES dbo.company_details(company_ID),
    invoice_date   DATE          NOT NULL,
    due_date       DATE          NOT NULL,
    payment_date   DATE          NULL,
    status         VARCHAR(10)   NOT NULL CHECK (status IN ('Open', 'Paid', 'Overdue')),
    created_date   DATETIME      NULL DEFAULT (GETDATE()),
    IsDeleted      BIT           NOT NULL DEFAULT (0)
);
GO

IF OBJECT_ID('dbo.description_details', 'U') IS NULL
CREATE TABLE dbo.description_details (
    description_ID   INT            NOT NULL PRIMARY KEY,
    invoiceId        INT            NOT NULL REFERENCES dbo.work_order_details(work_ID),
    Description      NVARCHAR(100)  NOT NULL,
    Quantity         INT            NOT NULL CHECK (Quantity > 0),
    UnitPrice        DECIMAL(12,2)  NOT NULL,
    TotalPrice       DECIMAL(14,2)  NOT NULL,   -- net amount = Quantity * UnitPrice
    percentage_value DECIMAL(5,2)   NOT NULL,   -- VAT rate in %
    tax_amount       DECIMAL(14,2)  NOT NULL,
    total_amount     DECIMAL(14,2)  NOT NULL,   -- gross amount incl. VAT
    created_date     DATETIME       NULL DEFAULT (GETDATE()),
    IsDeleted        BIT            NOT NULL DEFAULT (0)
);
GO

CREATE INDEX IX_work_order_company_date ON dbo.work_order_details (company_ID, invoice_date);
CREATE INDEX IX_description_invoice     ON dbo.description_details (invoiceId);
GO
