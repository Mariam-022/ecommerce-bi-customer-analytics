
import pandas as pd
from sklearn.cluster import KMeans


# Selected configuration based on model evaluation
N_CLUSTERS = 5
RANDOM_STATE = 42
N_INIT = 20


def train_kmeans(
    X_scaled: pd.DataFrame,
) -> tuple[KMeans, pd.Series]:
    """
    Train the K-Means model and assign cluster labels.

    Args:
        X_scaled: Preprocessed and scaled customer features.

    Returns:
        model: Fitted K-Means model.
        labels: Cluster assignment for each customer.
    """

    if X_scaled.empty:
        raise ValueError("Cannot train on an empty dataset.")

    if X_scaled.isna().any().any():
        raise ValueError("Input features contain missing values.")

    model = KMeans(
        n_clusters=N_CLUSTERS,
        random_state=RANDOM_STATE,
        n_init=N_INIT,
    )

    labels = model.fit_predict(X_scaled)

    labels = pd.Series(
        labels,
        index=X_scaled.index,
        name="cluster",
    )

    return model, labels
