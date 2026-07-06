# Power BI Dashboard Setup Guide

This guide details the step-by-step process of connecting Power BI Desktop to your provisioned AWS RDS PostgreSQL database and building interactive sales dashboards.

---

## 1. Retrieve RDS Credentials from Terraform

Once you run `terraform apply` in the `/infra` folder, Terraform will output your database configurations. You can retrieve these connection details at any time by running:

```bash
cd infra/
terraform output
```

Record the following outputted attributes:
- **RDS Endpoint** (`rds_endpoint`): E.g., `ecommerce-platform-db.c7x8y9z1.ap-south-1.rds.amazonaws.com:5432`
- **Database Name**: `ecommerce` (or the value set in `db_name` variable)
- **Master User**: `postgres` (or the value set in `db_username` variable)
- **Master Password**: The secret password you set in the `db_password` variable.

---

## 2. Connect Power BI Desktop to PostgreSQL

To ingest the database tables:
1. Open **Power BI Desktop**.
2. On the **Home** ribbon, click on **Get Data** and select **More...**.
3. Search for **PostgreSQL** and select **PostgreSQL database**, then click **Connect**.
4. In the configuration dialog, input:
   - **Server**: Enter the host endpoint address (extract the host from the `rds_endpoint` output, e.g. `ecommerce-platform-db.c7x8y9z1.ap-south-1.rds.amazonaws.com`).
   - **Database**: `ecommerce`.
   - **Data Connectivity Mode**: Select **Import** (recommended for high-performance dashboard caching and quick rendering) or **DirectQuery** (for real-time metrics, though it generates query traffic to RDS).
5. Click **OK**.
6. When prompted for credentials, select the **Database** tab (not Windows or Basic) and input:
   - **User name**: `postgres`
   - **Password**: Your database password.
7. Click **Connect**. If a warning about encryption support appears, click **OK** to connect using an unencrypted connection (RDS supports SSL by default, but Power BI might prompt a warning).

---

## 3. Data Model Selection

Power BI will display the list of available schemas. Rather than importing raw tables and defining complex modeling joins inside Power BI, we recommend importing our pre-configured analytical view **`v_sales_summary`**:

> [!TIP]
> The database view [views.sql](file:///C:/Users/omglo/.gemini/antigravity-ide/scratch/ecommerce-platform/sql/views.sql) joins customers, products, and order lines. This denormalized flat table simplifies visual modeling and reduces DAX overhead:
> ```sql
> SELECT * FROM v_sales_summary;
> ```

In the Navigator view:
1. Expand the `public` schema.
2. Check the box for **`v_sales_summary`**.
3. Select **Load** (or **Transform Data** to inspect/add calculated columns in Power Query).

---

## 4. Suggested Dashboard Visuals

After loading `v_sales_summary`, you will have a clean table of sales events. We suggest creating these visuals:

| Visual Type | Configuration (Fields) | Analytics Purpose |
| :--- | :--- | :--- |
| **Line Chart** | **Axis**: `order_date` (grouped by Day/Month)<br>**Values**: `item_revenue` | Displays overall revenue growth and sales velocity trend lines. |
| **Clustered Bar Chart** | **Y-Axis**: `product_name`<br>**X-Axis**: `item_revenue` (Sorted Descending) | Ranks the Top 10 best-selling items. |
| **Donut Chart** | **Legend**: `order_status`<br>**Values**: Count of `order_id` | Shows transaction fulfillment breakdown (Pending, Shipped, Delivered). |
| **Stacked Column Chart** | **X-Axis**: `order_date` (Month)<br>**Y-Axis**: `item_revenue`<br>**Legend**: `product_category` | Details category revenue contributions over time. |
| **Key Performance Indicator (KPI)** | **Indicator**: `item_revenue` (Sum)<br>**Trend axis**: `order_date` | Highlight total gross sales prominently. |

---

## 5. Configuring Scheduled Refresh

To publish this dashboard to the **Power BI Service** and enable auto-refreshes:
1. In Power BI Desktop, click **Publish** on the Home ribbon to save the `.pbix` file to your Power BI workspace.
2. In the Power BI Service web portal, navigate to the dataset's **Settings**.
3. Expand **Gateway Connection**. Because your RDS instance is hosted in private subnets, you must configure a **Power BI On-premises Data Gateway** running on an EC2 instance in the same VPC public subnets.

> [!CAUTION]
> **Security Configuration**: If connecting directly from the cloud (DirectQuery or Gatewayless), you must modify your RDS Security Group (`ecommerce-platform-rds-sg`) ingress rules to allow TCP port `5432` traffic from Power BI Service IP addresses. 
>
> It is highly recommended to use a gateway instead of opening database access to public IP ranges.

---

## 6. Security Note on "Publish to Web"

Power BI has an option to **"Publish to Web"** which generates a public URL.

> [!WARNING]
> Generating a "Publish to Web" link makes the entire dashboard data public. It requires no authentication, and anyone with the link can view your transactional logs.
>
> **Rules of Thumb**:
> - Only use "Publish to Web" for demonstration projects containing fake or synthetic seed data (like the seed data created in `sql/seed.sql`).
> - **NEVER** use "Publish to Web" with production systems containing real client data, email addresses, or transaction values.
