# Architecture Decision Record: Analytical Platform

- Status: Proposed; confirm after validating deployment and dataset constraints.
- Date: Record approval date.
- Decision owner: Record responsible maintainer.

## Context

The solution requires data extraction and transformation, dimensional analysis, OLAP operations, Python analysis and data mining, and two interactive reporting surfaces.

## Proposed architecture

- Source: selected e-commerce sample database.
- Data platform: Microsoft SQL Server.
- Analytical model: dimensional warehouse (Star or Snowflake, selected based on verified business process and grain).
- OLAP: SQL-based ROLAP unless implementation evidence justifies another architecture.
- Analytics: Python.
- Python dashboard: Streamlit and Plotly.
- Enterprise dashboard: Power BI.

## Decision criteria

- Compatibility with the source data.
- Clear fact-table grain and dimension conformance.
- Query and refresh performance.
- Reproducibility and maintainability.
- Team implementation and deployment constraints.

## Consequences

The final warehouse schema, OLAP server choice, and connection approach must be documented with rationale. This proposed decision is not evidence that these components have already been implemented.
