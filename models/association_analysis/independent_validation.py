
import pandas as pd
from sklearn.model_selection import train_test_split

from models.association_analysis.mining import (
    generate_association_rules,
    mine_frequent_itemsets,
)
from models.association_analysis.preprocessing import (
    prepare_customer_transactions,
    segment_customers_by_frequency,
)
from models.association_analysis.validation import (
    validate_association_rules,
)


def split_customer_transactions(
    transactions: pd.DataFrame,
    test_size: float = 0.30,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split customers into training and testing datasets.
    Each customer appears in exactly one subset.
    """
    if transactions.empty:
        raise ValueError("Transaction matrix is empty.")

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    if transactions.index.has_duplicates:
        raise ValueError("Customer IDs must be unique.")

    train_ids, test_ids = train_test_split(
        transactions.index,
        test_size=test_size,
        random_state=random_state,
    )

    train = transactions.loc[train_ids].copy()
    test = transactions.loc[test_ids].copy()

    return train, test


def evaluate_rules_on_test_data(
    test_transactions: pd.DataFrame,
    rules: pd.DataFrame,
) -> pd.DataFrame:
    """
    Evaluate training-discovered rules on unseen customers.
    """
    if rules.empty:
        return rules.copy()

    results = []

    for _, rule in rules.iterrows():
        antecedents = list(rule["antecedents"])
        consequents = list(rule["consequents"])

        antecedent_mask = (
            test_transactions[antecedents]
            .astype(bool)
            .all(axis=1)
        )

        consequent_mask = (
            test_transactions[consequents]
            .astype(bool)
            .all(axis=1)
        )

        antecedent_count = antecedent_mask.sum()
        consequent_count = consequent_mask.sum()
        both_count = (
            antecedent_mask & consequent_mask
        ).sum()

        total_customers = len(test_transactions)

        support = both_count / total_customers
        confidence = (
            both_count / antecedent_count
            if antecedent_count > 0
            else float("nan")
        )

        consequent_support = (
            consequent_count / total_customers
        )

        lift = (
            confidence / consequent_support
            if consequent_support > 0
            else float("nan")
        )

        results.append({
            "test_support": support,
            "test_confidence": confidence,
            "test_lift": lift,
            "test_antecedent_count": antecedent_count,
            "test_consequent_count": consequent_count,
            "test_cooccurrence_count": both_count,
        })

    return pd.concat(
        [
            rules.reset_index(drop=True).copy(),
            pd.DataFrame(results),
        ],
        axis=1,
    )


def run_independent_validation(
    df: pd.DataFrame,
    min_support: float = 0.05,
    min_confidence: float = 0.50,
    max_len: int = 3,
    test_size: float = 0.30,
    random_state: int = 42,
    alpha: float = 0.05,
) -> dict[str, dict[str, pd.DataFrame]]:
    """
    Mine association rules on training customers and
    independently evaluate them on testing customers.
    """
    frequency_groups = segment_customers_by_frequency(df)

    all_transactions = prepare_customer_transactions(df)

    results = {}

    for group_name in frequency_groups.cat.categories:
        customer_ids = frequency_groups[
            frequency_groups == group_name
        ].index

        group_transactions = all_transactions.loc[
            all_transactions.index.isin(customer_ids)
        ]

        if len(group_transactions) < 2:
            continue

        train, test = split_customer_transactions(
            group_transactions,
            test_size=test_size,
            random_state=random_state,
        )

        frequent_itemsets = mine_frequent_itemsets(
            train,
            min_support=min_support,
            max_len=max_len,
        )

        rules = generate_association_rules(
            frequent_itemsets,
            min_confidence=min_confidence,
        )

        test_rules = evaluate_rules_on_test_data(
            test,
            rules,
        )

        validated_rules = validate_association_rules(
            test,
            test_rules,
            alpha=alpha,
        )

        results[str(group_name)] = {
            "train_transactions": train,
            "test_transactions": test,
            "frequent_itemsets": frequent_itemsets,
            "training_rules": rules,
            "test_rules": test_rules,
            "validated_rules": validated_rules,
        }

    return results
