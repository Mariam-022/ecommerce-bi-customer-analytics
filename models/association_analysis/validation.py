
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact


def _benjamini_hochberg(
    p_values: np.ndarray,
) -> np.ndarray:
    """Apply Benjamini-Hochberg false discovery rate correction."""
    q_values = np.full(len(p_values), np.nan)

    valid_mask = np.isfinite(p_values)
    valid_p_values = p_values[valid_mask]

    total_tests = len(valid_p_values)

    if total_tests == 0:
        return q_values

    sorted_indices = np.argsort(valid_p_values)
    sorted_p_values = valid_p_values[sorted_indices]

    adjusted = (
        sorted_p_values
        * total_tests
        / np.arange(1, total_tests + 1)
    )

    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1]
    adjusted = np.clip(adjusted, 0, 1)

    valid_q_values = np.empty(total_tests)
    valid_q_values[sorted_indices] = adjusted

    q_values[valid_mask] = valid_q_values

    return q_values


def validate_association_rules(
    transactions: pd.DataFrame,
    rules: pd.DataFrame,
    alpha: float = 0.05,
) -> pd.DataFrame:
    """
    Statistically validate association rules using
    independence tests and Benjamini-Hochberg correction.
    """
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1.")

    if transactions.empty:
        raise ValueError("Transaction matrix is empty.")

    if not transactions.isin([0, 1]).all().all():
        raise ValueError("Transactions must contain binary values.")

    if rules.empty:
        return rules.copy()

    required_columns = ["antecedents", "consequents"]

    missing_columns = [
        column
        for column in required_columns
        if column not in rules.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing rule columns: {missing_columns}"
        )

    results = []

    for _, rule in rules.iterrows():
        antecedents = list(rule["antecedents"])
        consequents = list(rule["consequents"])

        required_items = antecedents + consequents

        missing_items = [
            item
            for item in required_items
            if item not in transactions.columns
        ]

        if missing_items:
            raise ValueError(
                f"Rule contains unknown items: {missing_items}"
            )

        antecedent_mask = transactions[
            antecedents
        ].astype(bool).all(axis=1)

        consequent_mask = transactions[
            consequents
        ].astype(bool).all(axis=1)

        both = int(
            (antecedent_mask & consequent_mask).sum()
        )
        antecedent_only = int(
            (antecedent_mask & ~consequent_mask).sum()
        )
        consequent_only = int(
            (~antecedent_mask & consequent_mask).sum()
        )
        neither = int(
            (~antecedent_mask & ~consequent_mask).sum()
        )

        contingency_table = np.array([
            [both, antecedent_only],
            [consequent_only, neither],
        ])

        row_totals = contingency_table.sum(axis=1)
        column_totals = contingency_table.sum(axis=0)

        if (
            (row_totals == 0).any()
            or (column_totals == 0).any()
        ):
            results.append({
                "test_statistic": np.nan,
                "p_value": np.nan,
                "statistical_test": "Not testable",
            })
            continue

        expected = np.outer(
            row_totals,
            column_totals,
        ) / contingency_table.sum()

        if (expected < 5).any():
            statistic, p_value = fisher_exact(
                contingency_table,
                alternative="two-sided",
            )
            test_name = "Fisher exact"
        else:
            statistic, p_value, _, _ = chi2_contingency(
                contingency_table,
                correction=False,
            )
            test_name = "Chi-square"

        results.append({
            "test_statistic": statistic,
            "p_value": p_value,
            "statistical_test": test_name,
        })

    validation_results = pd.DataFrame(results)

    validated_rules = rules.reset_index(drop=True).copy()

    validated_rules = pd.concat(
        [validated_rules, validation_results],
        axis=1,
    )

    validated_rules["q_value"] = _benjamini_hochberg(
        validated_rules["p_value"].to_numpy()
    )

    validated_rules["significant_fdr"] = (
        validated_rules["q_value"].notna()
        & (validated_rules["q_value"] < alpha)
    )

    return validated_rules
