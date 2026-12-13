
import numpy as np
import pandas as pd
import pytest

from models.association_analysis.validation import (
    _benjamini_hochberg,
    validate_association_rules,
)

# -------------------------
# Benjamini-Hochberg tests
# -------------------------

def test_benjamini_hochberg_correction():
    p_values = np.array([0.01, 0.04, 0.03, 0.20])

    q_values = _benjamini_hochberg(p_values)

    expected = np.array([0.04, 0.05333333, 0.05333333, 0.20])

    np.testing.assert_allclose(q_values, expected, atol=1e-7)


def test_benjamini_hochberg_preserves_nan_values():
    p_values = np.array([0.01, np.nan, 0.04])

    q_values = _benjamini_hochberg(p_values)

    assert np.isfinite(q_values[[0, 2]]).all()
    assert np.isnan(q_values[1]).all()


def test_benjamini_hochberg_handles_all_nan_values():
    p_values = np.array([np.nan, np.nan])

    q_values = _benjamini_hochberg(p_values)

    assert np.isnan(q_values).all()


def test_benjamini_hochberg_handles_empty_array():
    p_values = np.array([])

    q_values = _benjamini_hochberg(p_values)

    assert len(q_values) == 0


# -------------------------
# Statistical validation tests
# -------------------------

def test_validate_association_rules_uses_chi_square():
    transactions = pd.DataFrame({
        "Books": [1] * 40 + [0] * 60,
        "Toys": [1] * 30 + [0] * 70,
    })

    rules = pd.DataFrame({
        "antecedents": [frozenset(["Books"])],
        "consequents": [frozenset(["Toys"])],
    })

    result = validate_association_rules(
        transactions,
        rules,
    )

    assert result.loc[0, "statistical_test"] == "Chi-square"
    assert np.isfinite(result.loc[0, "p_value"])
    assert np.isfinite(result.loc[0, "test_statistic"])


def test_validate_association_rules_uses_fisher_exact():
    transactions = pd.DataFrame({
        "Books": [1, 1, 0, 0, 0, 0],
        "Toys": [1, 0, 1, 0, 0, 0],
    })

    rules = pd.DataFrame({
        "antecedents": [frozenset(["Books"])],
        "consequents": [frozenset(["Toys"])],
    })

    result = validate_association_rules(
        transactions,
        rules,
    )

    assert result.loc[0, "statistical_test"] == "Fisher exact"
    assert np.isfinite(result.loc[0, "p_value"])
    assert np.isfinite(result.loc[0, "test_statistic"])


def test_validate_association_rules_marks_untestable_rule():
    transactions = pd.DataFrame({
        "Books": [1, 1, 1, 1],
        "Toys": [0, 0, 0, 0],
    })

    rules = pd.DataFrame({
        "antecedents": [frozenset(["Books"])],
        "consequents": [frozenset(["Toys"])],
    })

    result = validate_association_rules(
        transactions,
        rules,
    )

    assert result.loc[0, "statistical_test"] == "Not testable"
    assert np.isnan(result.loc[0, "p_value"])
    assert np.isnan(result.loc[0, "q_value"])
    assert not result.loc[0, "significant_fdr"]


def test_validate_association_rules_applies_fdr():
    transactions = pd.DataFrame({
        "A": [1, 1, 1, 1, 0, 0, 0, 0, 0, 0],
        "B": [1, 1, 1, 1, 0, 0, 0, 0, 0, 0],
        "C": [1, 1, 1, 1, 0, 0, 0, 0, 0, 0],
    })

    rules = pd.DataFrame({
        "antecedents": [
            frozenset(["A"]),
            frozenset(["B"]),
        ],
        "consequents": [
            frozenset(["B"]),
            frozenset(["C"]),
        ],
    })

    result = validate_association_rules(
        transactions,
        rules,
        alpha=0.05,
    )

    assert "q_value" in result.columns
    assert "significant_fdr" in result.columns
    assert (result["q_value"] >= result["p_value"]).all()
    assert result["significant_fdr"].all()


# -------------------------
# Input validation tests
# -------------------------

@pytest.mark.parametrize("alpha", [0, 1, -0.1, 1.5])
def test_validate_association_rules_rejects_invalid_alpha(alpha):
    transactions = pd.DataFrame({"Books": [1, 0]})

    with pytest.raises(ValueError, match="alpha"):
        validate_association_rules(
            transactions,
            pd.DataFrame(),
            alpha=alpha,
        )


def test_validate_association_rules_rejects_empty_transactions():
    with pytest.raises(ValueError, match="empty"):
        validate_association_rules(
            pd.DataFrame(),
            pd.DataFrame(),
        )


def test_validate_association_rules_rejects_non_binary_transactions():
    transactions = pd.DataFrame({
        "Books": [1, 2],
    })

    with pytest.raises(ValueError, match="binary"):
        validate_association_rules(
            transactions,
            pd.DataFrame(),
        )


def test_validate_association_rules_rejects_missing_rule_columns():
    transactions = pd.DataFrame({
        "Books": [1, 0],
    })

    rules = pd.DataFrame({
        "antecedents": [frozenset(["Books"])],
    })

    with pytest.raises(ValueError, match="Missing rule columns"):
        validate_association_rules(
            transactions,
            rules,
        )


def test_validate_association_rules_rejects_unknown_items():
    transactions = pd.DataFrame({
        "Books": [1, 0, 1],
    })

    rules = pd.DataFrame({
        "antecedents": [frozenset(["Books"])],
        "consequents": [frozenset(["Toys"])],
    })

    with pytest.raises(ValueError, match="unknown items"):
        validate_association_rules(
            transactions,
            rules,
        )


def test_validate_association_rules_returns_empty_rules():
    transactions = pd.DataFrame({
        "Books": [1, 0, 1],
    })

    rules = pd.DataFrame()

    result = validate_association_rules(
        transactions,
        rules,
    )

    assert result.empty
