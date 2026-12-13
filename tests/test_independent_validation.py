
import numpy as np
import pandas as pd
import pytest

from models.association_analysis.independent_validation import (
    evaluate_rules_on_test_data,
    run_independent_validation,
    split_customer_transactions,
)

# -------------------------
# Fixtures
# -------------------------

@pytest.fixture
def sample_transactions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Books": [1, 1, 0, 0, 1, 0, 1, 0, 1, 0],
            "Toys": [1, 1, 0, 0, 0, 1, 1, 0, 1, 0],
            "Home": [0, 0, 1, 1, 0, 1, 0, 1, 0, 1],
        },
        index=range(1, 11),
    )


@pytest.fixture
def sample_rules() -> pd.DataFrame:
    return pd.DataFrame({
        "antecedents": [frozenset(["Books"])],
        "consequents": [frozenset(["Toys"])],
        "support": [0.4],
        "confidence": [0.8],
        "lift": [1.2],
    })


@pytest.fixture
def sample_orders() -> pd.DataFrame:
    rows = []

    categories = [
        "Books",
        "Toys",
        "Electronics",
        "Home",
        "Clothing",
        "Beauty",
    ]

    for customer_id in range(1, 31):
        for order_number in range(1, 5):
            rows.append({
                "customer_id": customer_id,
                "order_id": customer_id * 100 + order_number,
                "category": categories[
                    (customer_id + order_number) % len(categories)
                ],
            })

    return pd.DataFrame(rows)


# -------------------------
# Customer splitting tests
# -------------------------

def test_split_customer_transactions(sample_transactions):
    train, test = split_customer_transactions(
        sample_transactions,
        test_size=0.30,
        random_state=42,
    )

    assert len(train) + len(test) == len(sample_transactions)
    assert len(train) == 7
    assert len(test) == 3

    assert set(train.index).isdisjoint(set(test.index))
    assert set(train.index) | set(test.index) == set(
        sample_transactions.index
    )


def test_split_customer_transactions_is_reproducible(
    sample_transactions,
):
    train_1, test_1 = split_customer_transactions(
        sample_transactions,
        random_state=42,
    )

    train_2, test_2 = split_customer_transactions(
        sample_transactions,
        random_state=42,
    )

    assert train_1.index.tolist() == train_2.index.tolist()
    assert test_1.index.tolist() == test_2.index.tolist()


def test_split_customer_transactions_rejects_empty_data():
    with pytest.raises(ValueError, match="empty"):
        split_customer_transactions(pd.DataFrame())


def test_split_customer_transactions_rejects_invalid_test_size(
    sample_transactions,
):
    for test_size in [0, 1, -0.1, 1.5]:
        with pytest.raises(ValueError, match="test_size"):
            split_customer_transactions(
                sample_transactions,
                test_size=test_size,
            )


def test_split_customer_transactions_rejects_duplicate_customer_ids():
    transactions = pd.DataFrame(
        {"Books": [1, 0, 1]},
        index=[1, 1, 2],
    )

    with pytest.raises(ValueError, match="unique"):
        split_customer_transactions(transactions)


# -------------------------
# Test-data evaluation tests
# -------------------------

def test_evaluate_rules_on_test_data(
    sample_transactions,
    sample_rules,
):
    test_data = sample_transactions.iloc[:4]

    result = evaluate_rules_on_test_data(
        test_data,
        sample_rules,
    )

    assert len(result) == 1
    assert result.loc[0, "test_antecedent_count"] == 2
    assert result.loc[0, "test_consequent_count"] == 2
    assert result.loc[0, "test_cooccurrence_count"] == 2

    assert result.loc[0, "test_support"] == 0.5
    assert result.loc[0, "test_confidence"] == 1.0
    assert result.loc[0, "test_lift"] == 2.0


def test_evaluate_rules_returns_empty_for_empty_rules(
    sample_transactions,
):
    result = evaluate_rules_on_test_data(
        sample_transactions,
        pd.DataFrame(),
    )

    assert result.empty


def test_evaluate_rules_handles_missing_antecedent_occurrence(
    sample_rules,
):
    test_data = pd.DataFrame({
        "Books": [0, 0, 0, 0],
        "Toys": [1, 0, 1, 0],
    })

    result = evaluate_rules_on_test_data(
        test_data,
        sample_rules,
    )

    assert np.isnan(result.loc[0, "test_confidence"])
    assert np.isnan(result.loc[0, "test_lift"])
    assert result.loc[0, "test_antecedent_count"] == 0


def test_evaluate_rules_handles_missing_consequent_occurrence(
    sample_rules,
):
    test_data = pd.DataFrame({
        "Books": [1, 1, 0, 0],
        "Toys": [0, 0, 0, 0],
    })

    result = evaluate_rules_on_test_data(
        test_data,
        sample_rules,
    )

    assert result.loc[0, "test_support"] == 0
    assert result.loc[0, "test_confidence"] == 0
    assert np.isnan(result.loc[0, "test_lift"])


# -------------------------
# Full independent validation tests
# -------------------------

def test_run_independent_validation_returns_expected_structure(
    sample_orders,
):
    results = run_independent_validation(
        sample_orders,
        min_support=0.05,
        min_confidence=0.5,
        random_state=42,
    )

    assert isinstance(results, dict)
    assert results

    expected_keys = {
        "train_transactions",
        "test_transactions",
        "frequent_itemsets",
        "training_rules",
        "test_rules",
        "validated_rules",
    }

    for group_results in results.values():
        assert set(group_results.keys()) == expected_keys


def test_run_independent_validation_has_no_customer_overlap(
    sample_orders,
):
    results = run_independent_validation(
        sample_orders,
        random_state=42,
    )

    for group_results in results.values():
        train = group_results["train_transactions"]
        test = group_results["test_transactions"]

        assert set(train.index).isdisjoint(set(test.index))


def test_run_independent_validation_preserves_all_customers(
    sample_orders,
):
    results = run_independent_validation(
        sample_orders,
        random_state=42,
    )

    processed_ids = set()

    for group_results in results.values():
        train = group_results["train_transactions"]
        test = group_results["test_transactions"]

        processed_ids.update(train.index)
        processed_ids.update(test.index)

    assert processed_ids == set(sample_orders["customer_id"].unique())
