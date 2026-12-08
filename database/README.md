# Database Assets

SQL Server assets are grouped by responsibility:

- `schemas/`: database schema setup.
- `staging/`: source landing and staging objects.
- `transformations/`: repeatable cleaning and conformance logic.
- `warehouse/`: dimensional model DDL and load procedures.
- `olap/`: Slice, Dice, Roll-Up, Drill-Down, and Pivot queries.

Do not create schema-specific fact/dimension tables until source keys, relationships, business process, and fact grain are verified.
