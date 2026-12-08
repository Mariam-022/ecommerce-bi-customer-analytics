from pathlib import Path

import pandas as pd

from ecommerce_analytics.data.profiling import profile_csv


def test_profile_csv_reports_shape_and_missing_values(tmp_path: Path) -> None:
    source = tmp_path / "sample.csv"
    pd.DataFrame({"order_ref": [1, 2, 2], "amount": [10.0, None, None]}).to_csv(
        source, index=False
    )

    result = profile_csv(source)

    assert result["file_name"] == "sample.csv"
    assert result["row_count"] == 3
    assert result["column_count"] == 2
    assert result["duplicate_row_count"] == 1
    assert result["columns"][1]["missing_count"] == 2
