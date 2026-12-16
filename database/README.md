# Database Assets

This directory contains the SQL Server schema setup and OLAP query scripts included in the repository.

## Directory Structure

| File | Purpose |
|---|---|
| `schemas/00_create_schemas.sql` | Creates the project database schemas: `staging`, `clean`, `dw`, and `audit`. |
| `schemas/OLAP_Queries.sql` | Defines the sales cube view and provides OLAP query examples. |

## Database Requirements

The SQL assets target the `NEW_DWH` database.

The OLAP script expects the following existing dimensional warehouse objects:

- `dw.Fact_Sales`
- `dw.Dim_Customer`
- `dw.Dim_Product`
- `dw.Dim_Location`
- `dw.Dim_Order_Details`
- `dw.Dim_Date`

The repository does not currently include the complete DDL and ETL loading scripts required to create and populate these fact and dimension tables. They must already exist in the target SQL Server database before the OLAP queries or SQL Server-based analytics workflows can run.

## OLAP Operations

The OLAP query script demonstrates:

- Slice
- Dice
- Roll-up
- Drill-down
- Pivot
- Cube

It also defines `dw.vw_Sales_Cube` and includes a sanity check.

An optional nonclustered columnstore index example is included as commented SQL; it is not created by default.

## Execution Notes

1. Ensure SQL Server is available and the `NEW_DWH` database exists.
2. Ensure the required fact and dimension tables are populated.
3. Run `schemas/00_create_schemas.sql` where the project schemas need to be created.
4. Execute `schemas/OLAP_Queries.sql` against `NEW_DWH`.
