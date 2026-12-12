# Invoice Management System

![C#](https://img.shields.io/badge/C%23-239120?logo=csharp&logoColor=white)
![.NET 8](https://img.shields.io/badge/.NET%208-512BD4?logo=dotnet&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-CC2927?logo=microsoftsqlserver&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?logo=powerbi&logoColor=black)
![PySpark](https://img.shields.io/badge/PySpark-E25A1C?logo=apachespark&logoColor=white)

A full-stack invoice management web app built with **ASP.NET Core MVC, C# and Microsoft SQL Server**, extended with a **reporting layer** (SQL views, PySpark ETL and Power BI DAX measures) that turns invoice data into business KPIs.

The application follows the **Model-View-Controller (MVC)** pattern and uses Entity Framework Core for data access.

**Highlights**

- Invoice, client and product management with full CRUD, validation, pagination and filtering
- Layered .NET solution with repository pattern and separate business, data and model projects
- Star-schema reporting views and automated data-quality checks in T-SQL
- PySpark ETL pipeline (raw, cleaned, reporting layers) in Databricks notebook format
- 20+ DAX measures for Power BI: YTD, YoY growth, rolling averages, collection rate, client ranking

**Contents:** [Features](#features) · [Tech Stack](#tech-stack) · [Architecture](#project-architecture) · [Database](#database) · [Analytics](#invoice-analytics) · [Getting Started](#getting-started)

## Features

- **Invoice Management:** Create, view, update, and delete invoice records.
- **Client Management:** Maintain and manage client information.
- **Product Management:** Organize and manage product details.
- **CRUD Operations:** Implement complete Create, Read, Update, and Delete functionality.
- **Database Management:** Perform database operations using Entity Framework Core and LINQ queries.
- **Pagination & Filtering:** Simplify data navigation and record management.
- **Form Validation:** Implement server-side validation and error handling to maintain data accuracy.
- **Responsive Interface:** Provide a clean and user-friendly interface for efficient billing and record management.

## Tech Stack

| Category | Technologies |
|---|---|
| Backend | C#, ASP.NET Core MVC |
| Frontend | HTML, CSS, Bootstrap, jQuery, AJAX |
| Database | Microsoft SQL Server |
| ORM | Entity Framework Core |
| Query Language | LINQ |
| Analytics | Power BI, DAX, T-SQL views, PySpark, pandas, matplotlib |
| API Testing | Postman |
| Development Tools | Visual Studio, Git, GitHub |

## Project Architecture

The solution is organized into separate projects to maintain modularity and separation of concerns.

| Project | Purpose |
|---|---|
| `invoice_system` | Main web application |
| `invoice_system.business` | Business logic |
| `invoice_system.database` | Database-related operations |
| `invoice_system.model` | Application models |
| `invoice_system.repositories` | Repository layer |
| `invoice_system.utilities` | Shared utilities |

## Database

The application uses **Microsoft SQL Server** for relational data storage.

The repository includes `invoicescript.txt`, which contains SQL statements for creating the database tables and defining relationships.

The included script covers tables such as:
- Company Details
- Company Address
- Concern Person Details
- Country
- State
- City

## Invoice Analytics

The reporting layer (Power BI, DAX, SQL, PySpark) sits on top of the application database that turns invoice data into business KPIs: revenue growth, receivables, payment behaviour and client concentration.

![Invoice analytics dashboard](analytics/images/dashboard.png)

<sub>Rendered from sample data that follows the application's database schema. A one-page version of the dashboard is in [`docs/`](docs/index.html).</sub>

### Data flow

```mermaid
flowchart LR
    A[("SQL Server<br/>dbo.company_details<br/>dbo.work_order_details<br/>dbo.description_details")] --> B["SQL views<br/>rpt.fact_invoice_line<br/>rpt.dim_client · rpt.dim_date"]
    A -- CSV export --> C["PySpark ETL notebook<br/>(Databricks-ready)"]
    C --> D["Bronze<br/>raw, typed"] --> E["Silver<br/>joined + data-quality checks"] --> F["Gold<br/>star schema"]
    B --> G["Power BI model<br/>DAX measures"]
    F --> G
    G --> H["Dashboard<br/>KPIs · trends · ranking"]
```

### Data model (star schema)

```mermaid
erDiagram
    dim_client ||--o{ fact_invoice_line : "company_ID"
    dim_date ||--o{ fact_invoice_line : "date = invoice_date"
    fact_invoice_line {
        int description_ID PK
        int invoice_ID
        date invoice_date
        string status
        string service_line
        decimal net_amount
        decimal tax_amount
        decimal gross_amount
        int days_to_pay
    }
    dim_client {
        int company_ID PK
        string company_name
        string city
        string state
    }
    dim_date {
        date date PK
        int year
        int quarter
        int month_no
    }
```

### DAX measures

All measures are in [`analytics/dax/measures.dax`](analytics/dax/measures.dax). The main ones:

| Measure | Business question | DAX pattern |
|---|---|---|
| `Net Revenue`, `Gross Revenue`, `VAT Collected` | How much was invoiced? | `SUM` |
| `Avg Invoice Value` | What is a typical invoice worth? | `DIVIDE` |
| `Revenue YTD` | Where do we stand this year? | `TOTALYTD` |
| `Revenue YoY %` | Are we growing? | `SAMEPERIODLASTYEAR` |
| `Revenue Rolling 3M` | What is the short-term trend? | `DATESINPERIOD` |
| `Revenue Running Total` | Cumulative revenue across all years | `CALCULATE` + `ALL` |
| `Collection Rate %`, `Outstanding Amount` | How much is still unpaid? | `CALCULATE` with status filter |
| `Avg Days to Pay` | How fast do clients pay? | `AVERAGEX` over `SUMMARIZE` |
| `Client Rank`, `Top 5 Client Share %` | How concentrated is revenue? | `RANKX`, `TOPN` |
| `Service Share %` | Which services drive revenue? | `ALL` on one column |

```dax
Revenue YoY % =
VAR _py = [Revenue PY]
RETURN
    IF ( NOT ISBLANK ( _py ), DIVIDE ( [Net Revenue] - _py, _py ) )

Avg Days to Pay =
AVERAGEX (
    SUMMARIZE (
        FILTER ( fact_invoice_line, fact_invoice_line[status] = "Paid" ),
        fact_invoice_line[invoice_ID],
        fact_invoice_line[days_to_pay]
    ),
    fact_invoice_line[days_to_pay]
)

Top 5 Client Share % =
VAR _top5 = TOPN ( 5, ALL ( dim_client[company_name] ), [Net Revenue], DESC )
RETURN
    DIVIDE (
        CALCULATE ( [Net Revenue], _top5 ),
        CALCULATE ( [Net Revenue], ALL ( dim_client ) )
    )
```

### Sample results (2025)

| KPI | Value |
|---|---|
| Net Revenue | €4.01M (+24.3% vs. 2024) |
| Invoices / active clients | 243 / 24 |
| Avg Invoice Value | €16.5K |
| Collection Rate | 84.5% (€738K outstanding) |
| Avg Days to Pay | 30 days |
| Top 5 Client Share | 45.8% |

The Python script and the PySpark notebook both reproduce these numbers, which is how the DAX measures are cross-checked.

<table>
<tr>
<td><img src="analytics/images/monthly_revenue.png" alt="Monthly net revenue 2024 vs 2025"></td>
<td><img src="analytics/images/revenue_ytd.png" alt="Revenue year to date"></td>
</tr>
<tr>
<td><img src="analytics/images/top_clients.png" alt="Top 8 clients by net revenue"></td>
<td><img src="analytics/images/service_mix.png" alt="Service mix share of net revenue"></td>
</tr>
</table>

### Analytics folder

| Path | Content |
|---|---|
| `analytics/sql/01_invoice_tables.sql` | Invoice header and line tables (`work_order_details`, `description_details`) |
| `analytics/sql/02_reporting_views.sql` | `rpt` schema: fact and dimension views, calendar table, monthly aggregate |
| `analytics/sql/03_data_quality_checks.sql` | Checks run before each refresh (totals, tax, payment dates, orphans) |
| `analytics/dax/measures.dax` | Power BI measures |
| `analytics/databricks/invoice_etl_notebook.py` | PySpark bronze/silver/gold pipeline in Databricks notebook format |
| `analytics/scripts/generate_sample_data.py` | Reproducible synthetic dataset (seeded) |
| `analytics/scripts/build_dashboard.py` | KPI calculation and dashboard images |
| `analytics/data/` | Sample CSV export and `kpi_summary.json` |

### Run it

```bash
pip install -r analytics/requirements.txt
python analytics/scripts/generate_sample_data.py   # sample CSV export
python analytics/scripts/build_dashboard.py        # KPIs + dashboard images
python analytics/databricks/invoice_etl_notebook.py --local   # PySpark ETL (needs Java)
```

**Power BI:** connect to SQL Server, load `rpt.fact_invoice_line`, `rpt.dim_client` and `rpt.dim_date` (or the gold tables / CSV files), create the two relationships shown above, mark `dim_date` as the date table and paste the measures from `measures.dax`.

**Databricks:** import the notebook via *Workspace > Import*, upload the CSV files to a volume and set the `source_path` and `target_path` widgets. Tables are written in Delta format.

## Getting Started

### Prerequisites

Before running the application, ensure you have:

- Visual Studio 2022
- .NET 8 SDK
- Microsoft SQL Server
- SQL Server Management Studio (SSMS)

### Installation and Setup

**1. Clone the repository**

```bash
git clone https://github.com/shruti662/invoice-system.git
```

**2. Open the solution**

Navigate to the cloned repository and open:

```text
invoice_system.sln
```

using Visual Studio.

**3. Configure the database**

- Open SQL Server Management Studio.
- Create a database named `invoice_system`.
- Execute the SQL statements in `invoicescript.txt`.
- Configure the database connection string in the application's configuration to match your SQL Server instance.

**4. Restore dependencies**

Restore the NuGet packages through Visual Studio or the .NET CLI:

```bash
dotnet restore
```

**5. Build and run**

Build the solution and set the main MVC web application as the startup project in Visual Studio.

Run the application to access the Invoice Management System.

## Key Learning Outcomes

- Practical experience in **full-stack web application development**.
- Understanding of **ASP.NET Core MVC architecture** and separation of concerns.
- Hands-on implementation of **Entity Framework Core**, migrations, and LINQ queries.
- Experience with **relational database design** and SQL Server.
- Implementation of **CRUD operations, form validation, and error handling**.
- Working with frontend technologies to develop responsive and interactive interfaces.
- Designing a **star-schema reporting layer** and writing **DAX time-intelligence measures** for Power BI.
- Building a **bronze/silver/gold ETL pipeline** in PySpark with automated data-quality checks.

## Author

**Shruti Gadilkar**

M.Sc. Computer Science | University of Siegen

[GitHub Profile](https://github.com/shruti662)

---

⭐ If you find this project useful, feel free to explore the repository!
