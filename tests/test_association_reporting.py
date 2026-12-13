

import pandas as pd
import pytest

from models.association_analysis import reporting

# -------------------------
# Test fixtures and helpers
# -------------------------

def sample_validation_results():
    rules = pd.DataFrame({
        "antecedents": [
            frozenset(["Books"]),
            frozenset(["Toys"]),
        ],
        "consequents": [
            frozenset(["Toys"]),
            frozenset(["Home"]),
        ],
        "support": [0.30, 0.20],
        "confidence": [0.60, 0.50],
        "lift": [1.20, 0.90],
        "test_lift": [1.30, 0.80],
        "test_support": [0.25, 0.15],
        "test_confidence": [0.65, 0.45],
        "test_antecedent_count": [10, 8],
        "test_consequent_count": [9, 7],
        "test_cooccurrence_count": [5, 3],
        "p_value": [0.01, 0.02],
        "q_value": [0.02, 0.03],
        "test_statistic": [6.5, 5.4],
        "statistical_test": ["Chi-square", "Chi-square"],
        "significant_fdr": [True, True],
    })

    return {
        "Moderate-frequency": {
            "train_transactions": pd.DataFrame(
                {"Books": [1, 0, 1]}
            ),
            "test_transactions": pd.DataFrame(
                {"Books": [1, 0]}
            ),
            "validated_rules": rules,
        },
        "One-time": {
            "train_transactions": pd.DataFrame(
                {"Books": [1, 0]}
            ),
            "test_transactions": pd.DataFrame(
                {"Books": [0]}
            ),
            "validated_rules": pd.DataFrame(),
        },
    }


# -------------------------
# Rule naming tests
# -------------------------

def test_rule_name_creates_readable_identifier():
    row = pd.Series({
        "antecedents": frozenset(["Toys", "Books"]),
        "consequents": frozenset(["Home"]),
    })

    result = reporting._rule_name(row)

    assert result == "Books, Toys -> Home"


# -------------------------
# Summary tests
# -------------------------

def test_summarize_validation():
    results = sample_validation_results()

    summary = reporting._summarize_validation(results)

    assert len(summary) == 2
    assert set(summary["segment"]) == {
        "Moderate-frequency",
        "One-time",
    }

    moderate = summary[
        summary["segment"] == "Moderate-frequency"
    ].iloc[0]

    assert moderate["training_customers"] == 3
    assert moderate["testing_customers"] == 2
    assert moderate["discovered_rules"] == 2
    assert moderate["testable_rules"] == 2
    assert moderate["significant_rules_fdr"] == 2
    assert moderate["significant_positive_rules"] == 1
    assert moderate["significant_negative_rules"] == 1
    assert moderate["median_test_lift"] == 1.05


def test_summarize_validation_handles_empty_rules():
    results = {
        "One-time": {
            "train_transactions": pd.DataFrame(
                {"Books": [1, 0]}
            ),
            "test_transactions": pd.DataFrame(
                {"Books": [0]}
            ),
            "validated_rules": pd.DataFrame(),
        }
    }

    summary = reporting._summarize_validation(results)

    assert len(summary) == 1
    assert summary.loc[0, "discovered_rules"] == 0
    assert summary.loc[0, "testable_rules"] == 0
    assert summary.loc[0, "significant_rules_fdr"] == 0
    assert pd.isna(summary.loc[0, "median_test_lift"])


# -------------------------
# Rule detail tests
# -------------------------

def test_prepare_rule_details():
    results = sample_validation_results()

    details = reporting._prepare_rule_details(results)

    assert len(details) == 2
    assert "segment" in details.columns
    assert "rule" in details.columns

    assert set(details["rule"]) == {
        "Books -> Toys",
        "Toys -> Home",
    }

    assert set(details["segment"]) == {
        "Moderate-frequency",
    }


def test_prepare_rule_details_returns_empty_when_no_rules():
    results = {
        "One-time": {
            "validated_rules": pd.DataFrame(),
        }
    }

    details = reporting._prepare_rule_details(results)

    assert details.empty


# -------------------------
# Stability analysis tests
# -------------------------

def test_collect_stability_calculates_rule_frequencies(monkeypatch):
    monkeypatch.setattr(
        reporting,
        "RANDOM_SEEDS",
        [42, 43],
    )

    def fake_validation(*args, random_state, **kwargs):
        rules = pd.DataFrame({
            "antecedents": [
                frozenset(["Books"]),
            ],
            "consequents": [
                frozenset(["Toys"]),
            ],
            "test_lift": [1.5],
            "p_value": [0.01],
            "q_value": [0.02],
            "significant_fdr": [True],
        })

        return {
            "Moderate-frequency": {
                "validated_rules": rules,
            }
        }

    monkeypatch.setattr(
        reporting,
        "run_independent_validation",
        fake_validation,
    )

    df = pd.DataFrame({
        "customer_id": [1, 2],
        "order_id": [101, 201],
        "category": ["Books", "Toys"],
    })

    stability = reporting._collect_stability(
        df,
        min_support=0.05,
        min_confidence=0.50,
        max_len=3,
        test_size=0.30,
        alpha=0.05,
    )

    assert len(stability) == 1

    row = stability.iloc[0]

    assert row["rule"] == "Books -> Toys"
    assert row["discovery_count"] == 2
    assert row["significant_count"] == 2
    assert row["positive_significant_count"] == 2
    assert row["negative_significant_count"] == 0
    assert row["mean_test_lift"] == 1.5
    assert row["discovery_rate"] == 1.0
    assert row["significance_rate"] == 1.0


def test_collect_stability_returns_empty_when_no_rules(monkeypatch):
    monkeypatch.setattr(
        reporting,
        "RANDOM_SEEDS",
        [42],
    )

    monkeypatch.setattr(
        reporting,
        "run_independent_validation",
        lambda *args, **kwargs: {},
    )

    df = pd.DataFrame({
        "customer_id": [1],
        "order_id": [101],
        "category": ["Books"],
    })

    stability = reporting._collect_stability(
        df,
        min_support=0.05,
        min_confidence=0.50,
        max_len=3,
        test_size=0.30,
        alpha=0.05,
    )

    assert stability.empty
    assert "discovery_count" in stability.columns
    assert "significance_rate" in stability.columns


# -------------------------
# Metadata tests
# -------------------------

def test_write_metadata_documents_methodology(tmp_path):
    output_path = tmp_path / "metadata.txt"

    reporting._write_metadata(
        output_path,
        min_support=0.05,
        min_confidence=0.50,
        max_len=3,
        test_size=0.30,
        alpha=0.05,
    )

    assert output_path.exists()

    metadata = output_path.read_text(encoding="utf-8")

    assert "CUSTOMER-LEVEL CATEGORY ASSOCIATION ANALYSIS" in metadata
    assert "NOT conventional order-level Market Basket Analysis" in metadata
    assert "Minimum support: 0.05" in metadata
    assert "Minimum confidence: 0.5" in metadata
    assert "Testing proportion: 30%" in metadata
    assert "Benjamini-Hochberg" in metadata
    assert "Repeated split results are not independent replications" in metadata


# -------------------------
# Complete report generation test
# -------------------------

def test_generate_association_reports(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        reporting,
        "RANDOM_SEEDS",
        [42, 43],
    )

    def fake_validation(*args, **kwargs):
        rules = pd.DataFrame({
            "antecedents": [
                frozenset(["Books"]),
            ],
            "consequents": [
                frozenset(["Toys"]),
            ],
            "support": [0.30],
            "confidence": [0.60],
            "lift": [1.20],
            "test_lift": [1.30],
            "test_support": [0.25],
            "test_confidence": [0.65],
            "test_antecedent_count": [10],
            "test_consequent_count": [9],
            "test_cooccurrence_count": [5],
            "p_value": [0.01],
            "q_value": [0.02],
            "test_statistic": [6.5],
            "statistical_test": ["Chi-square"],
            "significant_fdr": [True],
        })

        return {
            "Moderate-frequency": {
                "train_transactions": pd.DataFrame(
                    {"Books": [1, 0, 1]}
                ),
                "test_transactions": pd.DataFrame(
                    {"Books": [1, 0]}
                ),
                "validated_rules": rules,
            }
        }

    monkeypatch.setattr(
        reporting,
        "run_independent_validation",
        fake_validation,
    )

    source_path = tmp_path / "orders.xlsx"

    pd.DataFrame({
        "customer_id": [1, 2],
        "order_id": [101, 201],
        "category": ["Books", "Toys"],
    }).to_excel(source_path, index=False)

    output_dir = tmp_path / "reports"

    reports = reporting.generate_association_reports(
        source_path=source_path,
        output_dir=output_dir,
    )

    expected_files = [
        "independent_validation_summary.csv",
        "validated_rules.csv",
        "rule_stability.csv",
        "analysis_metadata.txt",
    ]

    for filename in expected_files:
        assert (output_dir / filename).exists()

    assert set(reports.keys()) == {
        "summary",
        "validated_rules",
        "stability",
    }

    assert len(reports["summary"]) == 1
    assert len(reports["validated_rules"]) == 1
    assert len(reports["stability"]) == 1

    saved_summary = pd.read_csv(
        output_dir / "independent_validation_summary.csv"
    )

    saved_rules = pd.read_csv(
        output_dir / "validated_rules.csv"
    )

    assert len(saved_summary) == 1
    assert len(saved_rules) == 1
    assert saved_rules.loc[0, "rule"] == "Books -> Toys"


def test_generate_association_reports_rejects_empty_summary(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        reporting,
        "run_independent_validation",
        lambda *args, **kwargs: {},
    )

    source_path = tmp_path / "orders.xlsx"

    pd.DataFrame({
        "customer_id": [1],
        "order_id": [101],
        "category": ["Books"],
    }).to_excel(source_path, index=False)

    with pytest.raises(
        ValueError,
        match="No validation summary",
    ):
        reporting.generate_association_reports(
            source_path=source_path,
            output_dir=tmp_path / "reports",
        )
