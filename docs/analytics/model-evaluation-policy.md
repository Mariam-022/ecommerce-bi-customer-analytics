# Model Evaluation Policy

## Customer segmentation

Document feature definitions, reference date, transformations, scaling, selected cluster count, cluster sizes, silhouette score, and business interpretation. Cluster IDs do not have inherent meanings.

## Product association analysis

Document transaction grain, item identity, minimum support, confidence, lift, and the number of transactions supporting each rule. Association does not establish causation.

## Sales forecasting

Use chronological holdout or rolling-origin validation. Compare candidate models against a simple baseline. Report MAE and RMSE; use MAPE only when its denominator behavior is appropriate. Do not randomly shuffle time-series observations.

## Return prediction (conditional)

Only proceed if the final dataset contains reliable return labels linked to the correct sales grain. Exclude post-return information from predictors. Report precision, recall, F1, and suitable threshold-sensitive metrics; do not rely on accuracy alone.

## Reproducibility

Record training period, feature list, preprocessing, parameters, random seeds, package versions, evaluation split, and limitations.
