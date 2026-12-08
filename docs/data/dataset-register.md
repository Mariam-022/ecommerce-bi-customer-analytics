# Dataset Register

## Selected source

- Name: E-Commerce Sample Database
- Source: https://databasesample.com/datasets/ecommerce-sample-database
- Data character: Synthetic sample data, as identified during project planning.
- Planned use: E-commerce business intelligence and customer analytics.

## Verification status

The project planning discussion described a release with 31 tables and 174 columns. These figures are provisional until checked against the exact final downloaded release.

Before building transformations, record:
- Download date and exact release/version.
- License and redistribution terms.
- Exact filenames and file formats.
- Row count per file.
- Column names and data types.
- Primary keys and foreign-key relationships.
- Known data-quality issues.
- Whether the source is dirty, clean, or both.

## Data integrity rule

Original files in `data/raw/` are immutable. Never overwrite or manually edit them. Cleaning must produce separate outputs or be implemented as repeatable transformations.

## Required evidence

Maintain a verified file inventory and data dictionary. Do not invent table names, column names, relationships, or business definitions.
