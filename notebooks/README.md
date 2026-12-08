# Notebooks

Use notebooks for exploratory work, model experiments, and documented analytical walkthroughs.

Naming convention:
- `01_source_profiling.ipynb`
- `02_data_quality_assessment.ipynb`
- `03_exploratory_analysis.ipynb`
- `04_customer_segmentation.ipynb`
- `05_product_association_analysis.ipynb`
- `06_sales_forecasting.ipynb`
- `07_return_analysis.ipynb` (only if the labels and grain are suitable)

Keep reusable production logic in `src/`, not duplicated across notebooks. Clear notebook outputs containing sensitive or bulky data before committing.
