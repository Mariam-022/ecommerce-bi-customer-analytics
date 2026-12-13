
import pandas as pd

from models.association_analysis.mining import (
    generate_association_rules,
    mine_frequent_itemsets,
)
from models.association_analysis.preprocessing import (
    prepare_customer_transactions,
    segment_customers_by_frequency,
)


def run_stratified_analysis(
    df: pd.DataFrame,
    min_support: float = 0.05,
    min_confidence: float = 0.50,
    max_len: int = 3,
) -> dict[str, dict[str, pd.DataFrame]]:
    """
    Run customer-level category association analysis
    separately for each purchasing-frequency segment.
    """
    frequency_groups = segment_customers_by_frequency(df)

    results = {}

    for group_name in frequency_groups.cat.categories:
        customer_ids = frequency_groups[
            frequency_groups == group_name
        ].index

        group_data = df[
            df["customer_id"].isin(customer_ids)
        ]

        transactions = prepare_customer_transactions(
            group_data
        )

        frequent_itemsets = mine_frequent_itemsets(
            transactions,
            min_support=min_support,
            max_len=max_len,
        )

        rules = generate_association_rules(
            frequent_itemsets,
            min_confidence=min_confidence,
        )

        results[str(group_name)] = {
            "transactions": transactions,
            "frequent_itemsets": frequent_itemsets,
            "rules": rules,
        }

    return results
