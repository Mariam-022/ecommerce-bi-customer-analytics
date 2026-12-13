
from pathlib import Path

import pandas as pd

from models.association_analysis.independent_validation import (
    run_independent_validation,
)

DEFAULT_OUTPUT_DIR = Path("reports/association_analysis")
RANDOM_SEEDS = range(42, 52)


def _rule_name(row: pd.Series) -> str:
    """Create a consistent readable identifier for an association rule."""
    antecedents = ", ".join(sorted(row["antecedents"]))
    consequents = ", ".join(sorted(row["consequents"]))

    return f"{antecedents} -> {consequents}"


def _summarize_validation(
    results: dict,
) -> pd.DataFrame:
    """Build one summary row for each customer-frequency segment."""
    rows = []

    for segment, result in results.items():
        rules = result["validated_rules"]

        testable = (
            rules["p_value"].notna().sum()
            if not rules.empty
            else 0
        )

        significant = (
            rules["significant_fdr"].sum()
            if not rules.empty
            else 0
        )

        positive = (
            (
                rules["significant_fdr"]
                & (rules["test_lift"] > 1)
            ).sum()
            if not rules.empty
            else 0
        )

        negative = (
            (
                rules["significant_fdr"]
                & (rules["test_lift"] < 1)
            ).sum()
            if not rules.empty
            else 0
        )

        rows.append({
            "segment": segment,
            "training_customers": len(
                result["train_transactions"]
            ),
            "testing_customers": len(
                result["test_transactions"]
            ),
            "discovered_rules": len(rules),
            "testable_rules": int(testable),
            "significant_rules_fdr": int(significant),
            "significant_positive_rules": int(positive),
            "significant_negative_rules": int(negative),
            "median_test_lift": (
                rules["test_lift"].median()
                if not rules.empty
                else float("nan")
            ),
        })

    return pd.DataFrame(rows)


def _prepare_rule_details(results: dict) -> pd.DataFrame:
    """Combine detailed holdout validation results across segments."""
    frames = []

    for segment, result in results.items():
        rules = result["validated_rules"].copy()

        if rules.empty:
            continue

        rules.insert(0, "segment", segment)
        rules["rule"] = rules.apply(_rule_name, axis=1)

        frames.append(rules)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)



def _collect_stability(
    df: pd.DataFrame,
    min_support: float,
    min_confidence: float,
    max_len: int,
    test_size: float,
    alpha: float,
) -> pd.DataFrame:
    """Measure rule discovery and significance across repeated splits."""
    observations = []

    for seed in RANDOM_SEEDS:
        results = run_independent_validation(
            df,
            min_support=min_support,
            min_confidence=min_confidence,
            max_len=max_len,
            test_size=test_size,
            random_state=seed,
            alpha=alpha,
        )

        for segment, result in results.items():
            rules = result["validated_rules"]

            if rules.empty:
                continue

            for _, rule in rules.iterrows():
                observations.append({
                    "segment": segment,
                    "rule": _rule_name(rule),
                    "seed": seed,
                    "test_lift": rule["test_lift"],
                    "p_value": rule["p_value"],
                    "q_value": rule["q_value"],
                    "significant_fdr": rule["significant_fdr"],
                })

    if not observations:
        return pd.DataFrame(
            columns=[
                "segment",
                "rule",
                "discovery_count",
                "significant_count",
                "positive_significant_count",
                "negative_significant_count",
                "mean_test_lift",
                "discovery_rate",
                "significance_rate",
            ]
        )

    observations_df = pd.DataFrame(observations)

    stability = (
        observations_df
        .groupby(["segment", "rule"], as_index=False)
        .agg(
            discovery_count=("seed", "nunique"),
            significant_count=("significant_fdr", "sum"),
            positive_significant_count=(
                "significant_fdr",
                lambda values: int(
                    (
                        values
                        & (
                            observations_df.loc[
                                values.index,
                                "test_lift",
                            ] > 1
                        )
                    ).sum()
                ),
            ),
            negative_significant_count=(
                "significant_fdr",
                lambda values: int(
                    (
                        values
                        & (
                            observations_df.loc[
                                values.index,
                                "test_lift",
                            ] < 1
                        )
                    ).sum()
                ),
            ),
            mean_test_lift=("test_lift", "mean"),
        )
    )

    stability["discovery_rate"] = (
        stability["discovery_count"] / len(RANDOM_SEEDS)
    )

    stability["significance_rate"] = (
        stability["significant_count"]
        / stability["discovery_count"]
    )

    return stability.sort_values(
        ["segment", "discovery_count", "significant_count"],
        ascending=[True, False, False],
    )

def _write_metadata(
    output_path: Path,
    min_support: float,
    min_confidence: float,
    max_len: int,
    test_size: float,
    alpha: float,
) -> None:
    """Document analysis methodology and limitations."""
    metadata = f"""
CUSTOMER-LEVEL CATEGORY ASSOCIATION ANALYSIS
=============================================

Methodology
-----------
Unit of analysis:
    One customer, represented by the distinct categories
    purchased across their observed orders.

This is customer-level cross-purchase analysis.
It is NOT conventional order-level Market Basket Analysis.
Each source order contains one product, so same-order
product co-occurrence cannot be evaluated.

Customer segmentation:
    One-time: 1 order
    Low-frequency: 2-3 orders
    Moderate-frequency: 4-5 orders
    Frequent: 6-10 orders
    Very frequent: 11 or more orders

Independent validation:
    Customer-level random train/test split within each segment.
    Training proportion: {1 - test_size:.0%}
    Testing proportion: {test_size:.0%}
    Primary random seed: 42

Mining parameters:
    Minimum support: {min_support}
    Minimum confidence: {min_confidence}
    Maximum itemset length: {max_len}

Statistical validation:
    Chi-square test or Fisher exact test, depending on
    expected contingency-table frequencies.
    Benjamini-Hochberg FDR correction within each segment's
    testable rule family.
    Significance threshold: {alpha}

Stability analysis:
    Repeated random seeds: {list(RANDOM_SEEDS)}
    These repeated splits reuse many customers and are
    sensitivity analyses, not independent experiments.

Interpretation and limitations
-------------------------------
1. Association does not establish causation.
2. Rules are evaluated on customers not used to mine them
   within each individual split.
3. Frequency groups are defined using full observed order
   histories before customer-level splitting.
4. Customers with more orders have more opportunities to
   purchase additional categories. Stratification reduces
   but does not eliminate exposure-related bias.
5. Small segments, especially very frequent customers,
   can produce unstable estimates and untestable rules.
6. Positive lift indicates co-occurrence above independence;
   negative lift indicates co-occurrence below independence.
7. Repeated split results are not independent replications.
"""

    output_path.write_text(
        metadata.strip() + "\n",
        encoding="utf-8",
    )


def generate_association_reports(
    source_path: str | Path,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    min_support: float = 0.05,
    min_confidence: float = 0.50,
    max_len: int = 3,
    test_size: float = 0.30,
    alpha: float = 0.05,
) -> dict[str, pd.DataFrame]:
    """Generate independent validation and rule stability reports."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_excel(source_path)

    primary_results = run_independent_validation(
        df,
        min_support=min_support,
        min_confidence=min_confidence,
        max_len=max_len,
        test_size=test_size,
        random_state=42,
        alpha=alpha,
    )

    summary = _summarize_validation(primary_results)
    rule_details = _prepare_rule_details(primary_results)

    stability = _collect_stability(
        df,
        min_support=min_support,
        min_confidence=min_confidence,
        max_len=max_len,
        test_size=test_size,
        alpha=alpha,
    )

    if summary.empty:
        raise ValueError("No validation summary was generated.")

    if summary["segment"].duplicated().any():
        raise ValueError("Duplicate segments in validation summary.")

    if not summary["significant_positive_rules"].le(
        summary["significant_rules_fdr"]
    ).all():
        raise ValueError("Invalid positive-rule counts.")

    summary.to_csv(
        output_dir / "independent_validation_summary.csv",
        index=False,
    )

    rule_details.to_csv(
        output_dir / "validated_rules.csv",
        index=False,
    )

    stability.to_csv(
        output_dir / "rule_stability.csv",
        index=False,
    )

    _write_metadata(
        output_dir / "analysis_metadata.txt",
        min_support,
        min_confidence,
        max_len,
        test_size,
        alpha,
    )

    return {
        "summary": summary,
        "validated_rules": rule_details,
        "stability": stability,
    }
