# Databricks notebook source
# MAGIC %md
# MAGIC # Invoice ETL: Bronze -> Silver -> Gold
# MAGIC PySpark version of the invoice reporting pipeline, written as a Databricks notebook
# MAGIC (import via *Workspace > Import*). It reads the CSV export of the invoice_system
# MAGIC database, cleans and validates it, and publishes the star schema that Power BI reads.
# MAGIC
# MAGIC | Layer  | Tables | Purpose |
# MAGIC |--------|--------|---------|
# MAGIC | Bronze | `bronze_clients`, `bronze_invoices`, `bronze_invoice_lines` | raw CSV, typed, with load timestamp |
# MAGIC | Silver | `silver_fact_invoice_line` | joined, deduplicated, validated invoice lines |
# MAGIC | Gold   | `gold_dim_client`, `gold_dim_date`, `gold_fact_invoice_line`, `gold_monthly_revenue` | Power BI model |
# MAGIC
# MAGIC The same script also runs locally with `pip install pyspark`:
# MAGIC `python analytics/databricks/invoice_etl_notebook.py --local`

# COMMAND ----------

import sys
from pyspark.sql import SparkSession, DataFrame, Window
from pyspark.sql import functions as F

LOCAL = "--local" in sys.argv

if LOCAL:
    from pathlib import Path
    spark = SparkSession.builder.master("local[2]").appName("invoice-etl").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    ROOT = Path(__file__).resolve().parents[1]
    SOURCE_PATH = str(ROOT / "data")
    TARGET_PATH = str(ROOT / "data" / "_lakehouse")
    TABLE_FORMAT = "parquet"   # Delta Lake is built into Databricks; plain Parquet locally
else:
    dbutils.widgets.text("source_path", "/Volumes/main/invoice/raw")      # noqa: F821
    dbutils.widgets.text("target_path", "/Volumes/main/invoice/lakehouse")  # noqa: F821
    SOURCE_PATH = dbutils.widgets.get("source_path")  # noqa: F821
    TARGET_PATH = dbutils.widgets.get("target_path")  # noqa: F821
    TABLE_FORMAT = "delta"


def save(df: DataFrame, name: str) -> None:
    df.write.mode("overwrite").format(TABLE_FORMAT).save(f"{TARGET_PATH}/{name}")
    print(f"{name:<26} {df.count():>6} rows")


def read_csv(name: str) -> DataFrame:
    return (spark.read.option("header", True).option("inferSchema", True)
            .csv(f"{SOURCE_PATH}/{name}.csv")
            .withColumn("_loaded_at", F.current_timestamp()))

# COMMAND ----------

# MAGIC %md ## Bronze: raw ingest

# COMMAND ----------

bronze_clients = read_csv("dim_client")
bronze_invoices = read_csv("work_order_details")
bronze_lines = read_csv("description_details")

save(bronze_clients, "bronze_clients")
save(bronze_invoices, "bronze_invoices")
save(bronze_lines, "bronze_invoice_lines")

# COMMAND ----------

# MAGIC %md ## Silver: clean, join and validate

# COMMAND ----------

invoices = (bronze_invoices
    .withColumn("invoice_date", F.to_date("invoice_date"))
    .withColumn("due_date", F.to_date("due_date"))
    .withColumn("payment_date", F.to_date("payment_date"))
    .dropDuplicates(["work_ID"]))

lines = (bronze_lines
    .dropDuplicates(["description_ID"])
    .withColumn("net_amount", F.col("TotalPrice").cast("decimal(14,2)"))
    .withColumn("tax_amount", F.col("tax_amount").cast("decimal(14,2)"))
    .withColumn("gross_amount", F.col("total_amount").cast("decimal(14,2)")))

silver = (lines.join(invoices, lines.invoiceId == invoices.work_ID, "inner")
    .select(
        "description_ID",
        F.col("work_ID").alias("invoice_ID"),
        "invoice_no", "company_ID", "invoice_date", "due_date", "payment_date", "status",
        F.col("Description").alias("service_line"),
        F.col("Quantity").alias("quantity"),
        F.col("UnitPrice").alias("unit_price"),
        "net_amount",
        F.col("percentage_value").alias("vat_rate"),
        "tax_amount", "gross_amount",
        F.datediff("payment_date", "invoice_date").alias("days_to_pay"),
    ))

# Data-quality rules (same as sql/03_data_quality_checks.sql)
checks = {
    "line total != qty * price": F.abs(F.col("net_amount") - F.col("quantity") * F.col("unit_price")) > 0.01,
    "gross != net + tax": F.abs(F.col("gross_amount") - F.col("net_amount") - F.col("tax_amount")) > 0.01,
    "paid without valid payment date": (F.col("status") == "Paid")
        & (F.col("payment_date").isNull() | (F.col("payment_date") < F.col("invoice_date"))),
}
for rule, condition in checks.items():
    bad = silver.filter(condition).count()
    print(f"DQ check  {rule:<34} {bad} failing rows")
    assert bad == 0, f"Data-quality check failed: {rule}"

orphans = lines.join(invoices, lines.invoiceId == invoices.work_ID, "left_anti").count()
assert orphans == 0, f"{orphans} invoice lines have no invoice header"

save(silver, "silver_fact_invoice_line")

# COMMAND ----------

# MAGIC %md ## Gold: star schema for Power BI

# COMMAND ----------

gold_dim_client = (bronze_clients
    .select("company_ID", "company_name", "city", "state", "country", "segment",
            F.to_date("created_date").alias("client_since")))

bounds = silver.agg(F.min("invoice_date").alias("d0"), F.max("invoice_date").alias("d1")).first()
gold_dim_date = (spark.sql(
        f"SELECT explode(sequence(to_date('{bounds.d0.year}-01-01'), "
        f"to_date('{bounds.d1.year}-12-31'), interval 1 day)) AS date")
    .withColumn("year", F.year("date"))
    .withColumn("quarter", F.quarter("date"))
    .withColumn("month_no", F.month("date"))
    .withColumn("month_name", F.date_format("date", "MMM"))
    .withColumn("month_start", F.trunc("date", "month"))
    .withColumn("is_weekday", (F.dayofweek("date").between(2, 6)).cast("int")))

w_year = Window.partitionBy(F.year("month_start")).orderBy("month_start")
gold_monthly = (silver
    .groupBy(F.trunc("invoice_date", "month").alias("month_start"))
    .agg(F.countDistinct("invoice_ID").alias("invoices"),
         F.sum("net_amount").alias("net_revenue"),
         F.sum("tax_amount").alias("vat_collected"),
         F.sum("gross_amount").alias("gross_revenue"))
    .withColumn("revenue_ytd", F.sum("net_revenue").over(w_year))
    .orderBy("month_start"))

save(gold_dim_client, "gold_dim_client")
save(gold_dim_date, "gold_dim_date")
save(silver, "gold_fact_invoice_line")
save(gold_monthly, "gold_monthly_revenue")

# COMMAND ----------

# MAGIC %md ## Quick check: yearly totals (should match the DAX `Net Revenue` and `Revenue YoY %` measures)

# COMMAND ----------

yearly = (gold_monthly.groupBy(F.year("month_start").alias("year"))
          .agg(F.sum("net_revenue").alias("net_revenue")).orderBy("year"))
w = Window.orderBy("year")
yearly = yearly.withColumn(
    "yoy_pct", F.round((F.col("net_revenue") / F.lag("net_revenue").over(w) - 1) * 100, 1))
yearly.show()
