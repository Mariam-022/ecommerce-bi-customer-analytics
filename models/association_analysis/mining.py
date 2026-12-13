
import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules


def mine_frequent_itemsets(
    transactions: pd.DataFrame,
    min_support: float = 0.05,
    max_len: int = 3,
) -> pd.DataFrame:
    """
    Discover frequent category combinations using Apriori.
    """

    if transactions.empty:
        raise ValueError("Transaction matrix is empty.")

    if not 0 < min_support <= 1:
        raise ValueError("min_support must be between 0 and 1.")

    if max_len < 1:
        raise ValueError("max_len must be at least 1.")

    if not transactions.isin([0, 1]).all().all():
        raise ValueError("Transactions must contain binary values.")

    frequent_itemsets = apriori(
        transactions.astype(bool),
        min_support=min_support,
        use_colnames=True,
        max_len=max_len,
    )

    if frequent_itemsets.empty:
        return frequent_itemsets

    frequent_itemsets["itemset_size"] = (
        frequent_itemsets["itemsets"].apply(len)
    )

    return frequent_itemsets.sort_values(
        by=["support", "itemset_size"],
        ascending=[False, True],
    ).reset_index(drop=True)


def generate_association_rules(
    frequent_itemsets: pd.DataFrame,
    min_confidence: float = 0.5,
) -> pd.DataFrame:
    """
    Generate association rules from frequent itemsets.
    """

    if not 0 <= min_confidence <= 1:
        raise ValueError(
            "min_confidence must be between 0 and 1."
        )

    if frequent_itemsets.empty:
        return pd.DataFrame()

    # Association rules require itemsets containing
    # at least two items.
    if not frequent_itemsets["itemsets"].apply(
        lambda itemset: len(itemset) >= 2
    ).any():
        return pd.DataFrame()

    rules = association_rules(
        frequent_itemsets,
        metric="confidence",
        min_threshold=min_confidence,
    )

    if rules.empty:
        return rules

    rules = rules.sort_values(
        by=["lift", "confidence", "support"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    return rules
