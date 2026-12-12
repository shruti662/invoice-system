# Invoice Management System

An invoice management web app built with ASP.NET Core MVC, C# and SQL Server, plus a small reporting layer that turns the invoice data into Power BI KPIs.

## Application

- Create, edit and delete invoices, clients and products
- Entity Framework Core with LINQ, server-side validation, pagination and filtering
- Layered solution: web app, business, repositories, database, model and utilities projects

**Stack:** C#, ASP.NET Core MVC, Entity Framework Core, SQL Server, Bootstrap, jQuery/AJAX

## Analytics

![Invoice analytics dashboard](analytics/images/dashboard.png)

<sub>Built on sample data that follows the app's database schema.</sub>

The reporting layer sits on top of the application database:

1. **SQL views** (`analytics/sql/`) build a star schema: `fact_invoice_line`, `dim_client` and `dim_date`. Data-quality checks run before each refresh.
2. **PySpark ETL** (`analytics/databricks/`) loads the CSV export in three stages (raw, cleaned, reporting) and can be imported as a Databricks notebook.
3. **DAX measures** (`analytics/dax/measures.dax`) for the Power BI model: revenue YTD, YoY growth, rolling 3 months, collection rate, average days to pay, and client ranking.

```dax
Revenue YoY % =
VAR _py = [Revenue PY]
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( [Net Revenue] - _py, _py ) )
```

The Python scripts compute the same KPIs, which I use to check the DAX results.

## Getting started

**App:** create a database called `invoice_system` in SQL Server, run `invoicescript.txt`, set the connection string, then open `invoice_system.sln` in Visual Studio 2022 (.NET 8) and run it.

**Analytics:**

```bash
pip install -r analytics/requirements.txt
python analytics/scripts/generate_sample_data.py
python analytics/scripts/build_dashboard.py
python analytics/databricks/invoice_etl_notebook.py --local   # needs Java
```

In Power BI, load the three `rpt` views (or the CSV files), link `dim_client` and `dim_date` to the fact table, mark `dim_date` as the date table, and add the measures from `measures.dax`.

---

Shruti Gadilkar · M.Sc. Computer Science, University of Siegen · [GitHub](https://github.com/shruti662)
