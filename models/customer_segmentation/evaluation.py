
import pandas as pd

from sklearn.metrics import (
    silhouette_score,
    davies_bouldin_score,
    calinski_harabasz_score,
)


def evaluate_clustering(
    X_scaled: pd.DataFrame,
    labels: pd.Series,
    inertia: float,
) -> dict:
    """
    Calculate clustering evaluation metrics.
    """

    unique_clusters = labels.nunique()

    if unique_clusters < 2:
        raise ValueError(
            "At least two clusters are required for evaluation."
        )

    if unique_clusters >= len(labels):
        raise ValueError(
            "Number of clusters must be smaller than observations."
        )

    if len(X_scaled) != len(labels):
        raise ValueError(
            "Features and cluster labels have different lengths."
        )

    metrics = {
        "silhouette_score": silhouette_score(
            X_scaled, labels
        ),
        "inertia": inertia,
        "davies_bouldin_score": davies_bouldin_score(
            X_scaled, labels
        ),
        "calinski_harabasz_score": calinski_harabasz_score(
            X_scaled, labels
        ),
    }

    return metrics


def get_cluster_distribution(
    labels: pd.Series,
) -> pd.DataFrame:
    """
    Calculate customer counts and percentages per cluster.
    """

    distribution = (
        labels.value_counts()
        .sort_index()
        .rename("customer_count")
        .to_frame()
    )

    distribution["percentage"] = (
        distribution["customer_count"]
        / len(labels)
        * 100
    )

    return distribution.reset_index(names="cluster")
