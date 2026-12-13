
from pathlib import Path

import pandas as pd

from models.customer_segmentation.clustering import train_kmeans
from models.customer_segmentation.evaluation import (
    evaluate_clustering,
    get_cluster_distribution,
)
from models.customer_segmentation.preprocessing import (
    load_customer_data,
    prepare_features,
)
from models.customer_segmentation.profiling import (
    profile_customer_segments,
)

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Input dataset
DATA_PATH = (
    PROJECT_ROOT
    / "reports"
    / "python_analysis"
    / "customer_features_rfm.csv"
)

# Output directory
OUTPUT_DIR = (
    PROJECT_ROOT
    / "reports"
    / "customer_segmentation"
)


def run_pipeline() -> None:
    """
    Execute the complete customer segmentation workflow.
    """

    print("=" * 60)
    print("CUSTOMER SEGMENTATION PIPELINE")
    print("=" * 60)

    # 1. Load customer data
    print("\n[1/5] Loading customer data...")

    df = load_customer_data(DATA_PATH)

    print(f"Customers loaded: {len(df):,}")

    # 2. Preprocess features
    print("\n[2/5] Preparing features...")

    X_scaled, scaler = prepare_features(df)

    print(f"Features prepared: {X_scaled.shape[1]}")

    # 3. Train K-Means
    print("\n[3/5] Training K-Means model...")

    model, labels = train_kmeans(X_scaled)

    # Customer-level cluster assignments
    customer_results = df.copy()
    customer_results["cluster"] = labels

    print(f"Clusters generated: {labels.nunique()}")

    # 4. Evaluate clustering
    print("\n[4/5] Evaluating model...")

    metrics = evaluate_clustering(
        X_scaled,
        labels,
        model.inertia_,
    )

    for metric, value in metrics.items():
        print(f"{metric}: {value:.4f}")

    # Cluster distribution
    distribution = get_cluster_distribution(labels)

    print("\nCluster distribution:")
    print(distribution.to_string(index=False))

    # Generate business segment profiles
    profile = profile_customer_segments(customer_results)

    print("\nCustomer segment profiles:")
    print(profile.to_string(index=False))

    # 5. Save outputs
    print("\n[5/5] Saving outputs...")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Customer-level cluster assignments
    customer_results.to_csv(
        OUTPUT_DIR / "customer_segments.csv",
        index=False,
    )

    # Evaluation metrics
    pd.DataFrame(
        [metrics]
    ).to_csv(
        OUTPUT_DIR / "evaluation_metrics.csv",
        index=False,
    )

    # Cluster distribution
    distribution.to_csv(
        OUTPUT_DIR / "cluster_distribution.csv",
        index=False,
    )

    # Customer segment profiles
    profile.to_csv(
        OUTPUT_DIR / "segment_profile.csv",
        index=False,
    )

    print(f"\nOutputs saved to: {OUTPUT_DIR}")

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    run_pipeline()
