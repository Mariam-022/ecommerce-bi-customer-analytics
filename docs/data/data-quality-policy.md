# Data Quality and Lineage Policy

1. Preserve source files unchanged.
2. Profile files before writing schema-specific transformations.
3. Define validation rules with business meaning.
4. Separate rejected/quarantined records from accepted records.
5. Record input, output, row counts, and execution time for each ETL run.
6. Document treatment of missing values, duplicates, invalid keys, inconsistent categories, and date/number parsing.
7. Do not remove outliers solely because they are statistically unusual; investigate their business meaning.
8. Reconcile source and target row counts and important measures.
9. Keep sensitive information out of version control and published reports.
