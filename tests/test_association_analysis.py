
import pandas as pd
import pytest

from models.association_analysis.mining import (
    generate_association_rules,
    mine_frequent_itemsets,
)
from models.association_analysis.preprocessing import (
    load_transaction_data,
    prepare_customer_transactions,
    segment_customers_by_frequency,
)


@pytest.fixture
def sample_orders() -> pd.DataFrame:
    return pd.DataFrame({
        "customer_id": [1, 1, 2, 2, 2, 3, 3, 3, 3],
        "order_id": [101, 102, 201, 202, 203, 301, 302, 303, 304],
        "category": [
            "Books",
            "Electronics",
            "Books",
            "Toys",
            "Electronics",
            "Books",
            "Toys",
            "Electronics",
            "Home",
        ],
    })


# -------------------------
# Preprocessing tests
# -------------------------

def test_prepare_customer_transactions(sample_orders):
    transactions = prepare_customer_transactions(sample_orders)

    assert transactions.shape == (3, 4)
    assert transactions.index.is_unique
    assert transactions.columns.tolist() == [
        "Books",
        "Electronics",
        "Home",
        "Toys",
    ]

    assert transactions.loc[1, "Books"] == 1
    assert transactions.loc[1, "Home"] == 0
    assert transactions.loc[3, "Home"] == 1

    assert transactions.isin([0, 1]).all().all()


def test_prepare_customer_transactions_rejects_empty_data():
    with pytest.raises(ValueError, match="empty"):
        prepare_customer_transactions(pd.DataFrame())


def test_prepare_customer_transactions_rejects_missing_columns():
    df = pd.DataFrame({
        "customer_id": [1],
        "category": ["Books"],
    })

    with pytest.raises(ValueError, match="Missing required columns"):
        prepare_customer_transactions(df)


def test_prepare_customer_transactions_rejects_missing_values():
    df = pd.DataFrame({
        "customer_id": [1],
        "order_id": [101],
        "category": [None],
    })

    with pytest.raises(ValueError, match="missing values"):
        prepare_customer_transactions(df)


def test_load_transaction_data_reads_excel(sample_orders, tmp_path):
    source = tmp_path / "orders.xlsx"
    sample_orders.to_excel(source, index=False)

    result = load_transaction_data(source)

    assert len(result) == len(sample_orders)
    assert result.columns.tolist() == sample_orders.columns.tolist()


def test_load_transaction_data_rejects_missing_file(tmp_path):
    source = tmp_path / "missing.xlsx"

    with pytest.raises(FileNotFoundError):
        load_transaction_data(source)


def test_segment_customers_by_frequency(sample_orders):
    segments = segment_customers_by_frequency(sample_orders)

    assert segments.loc[1] == "Low-frequency"
    assert segments.loc[2] == "Low-frequency"
    assert segments.loc[3] == "Moderate-frequency"


def test_segment_customers_by_frequency_rejects_missing_values():
    df = pd.DataFrame({
        "customer_id": [1],
        "order_id": [None],
    })

    with pytest.raises(ValueError, match="missing values"):
        segment_customers_by_frequency(df)


# -------------------------
# Mining tests
# -------------------------

def test_mine_frequent_itemsets():
    transactions = pd.DataFrame({
        "Books": [1, 1, 1, 0],
        "Toys": [1, 1, 0, 0],
        "Home": [0, 0, 1, 1],
    })

    itemsets = mine_frequent_itemsets(
        transactions,
        min_support=0.5,
        max_len=2,
    )

    assert not itemsets.empty
    assert "itemsets" in itemsets.columns
    assert "support" in itemsets.columns
    assert (itemsets["support"] >= 0.5).all()
    assert itemsets["itemset_size"].max() <= 2


def test_mine_frequent_itemsets_rejects_invalid_support():
    transactions = pd.DataFrame({"Books": [1, 0]})

    with pytest.raises(ValueError, match="min_support"):
        mine_frequent_itemsets(
            transactions,
            min_support=0,
        )


def test_mine_frequent_itemsets_rejects_non_binary_data():
    transactions = pd.DataFrame({"Books": [1, 2]})

    with pytest.raises(ValueError, match="binary"):
        mine_frequent_itemsets(transactions)


def test_generate_association_rules():
    transactions = pd.DataFrame({
        "Books": [1, 1, 1, 0],
        "Toys": [1, 1, 0, 0],
        "Home": [0, 0, 1, 1],
    })

    itemsets = mine_frequent_itemsets(
        transactions,
        min_support=0.5,
        max_len=2,
    )

    rules = generate_association_rules(
        itemsets,
        min_confidence=0.5,
    )

    assert not rules.empty
    assert {
        "antecedents",
        "consequents",
        "support",
        "confidence",
        "lift",
    }.issubset(rules.columns)


def test_generate_association_rules_returns_empty_for_single_items():
    itemsets = pd.DataFrame({
        "itemsets": [
            frozenset(["Books"]),
            frozenset(["Toys"]),
        ],
        "support": [0.8, 0.7],
    })

    rules = generate_association_rules(itemsets)

    assert rules.empty


def test_generate_association_rules_rejects_invalid_confidence():
    with pytest.raises(ValueError, match="min_confidence"):
        generate_association_rules(
            pd.DataFrame(),
            min_confidence=1.5,
        )
