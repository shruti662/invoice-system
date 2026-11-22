# Invoice Management System

A full-stack **Invoice Management System** developed using **ASP.NET Core MVC, C#, and Microsoft SQL Server** to streamline invoice, client, and product management through a structured and user-friendly web application.

The application follows the **Model-View-Controller (MVC)** architectural pattern and uses Entity Framework Core for database operations and efficient data management.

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

## Author

**Shruti Gadilkar**

M.Sc. Computer Science | University of Siegen

[GitHub Profile](https://github.com/shruti662)

---

⭐ If you find this project useful, feel free to explore the repository!
