"""Profile CSV files without changing their contents."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ecommerce_analytics.data.profiling import profile_directory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output-dir", type=Path, default=Path("reports/data-profiling"))
    args = parser.parse_args()

    profiles = profile_directory(args.input_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path = args.output_dir / "csv_profile.json"
    output_path.write_text(json.dumps(profiles, indent=2), encoding="utf-8")

    print(f"Profiled {len(profiles)} CSV file(s).")
    print(f"Profile written to: {output_path}")


if __name__ == "__main__":
    main()
