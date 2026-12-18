
import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "incidents.csv"
)

DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "datasets"
    / "raw"
    / "documents"
    / "itsm_knowledge"
)


def percentage(count, total):
    return count / total * 100 if total else 0


def distribution_table(series, total):
    counts = series.value_counts(dropna=False)

    lines = [
        "| Value | Incident count | Percentage |",
        "|---|---:|---:|",
    ]

    for value, count in counts.items():
        lines.append(
            f"| {value} | {count:,} | {percentage(count, total):.2f}% |"
        )

    return "\n".join(lines)


def generate_documents(data):

    total = len(data)

    documents = {}

    documents["incident_overview.md"] = f"""# ITSM Incident Dataset Overview

## Dataset scope

This knowledge article describes an anonymized enterprise ITSM incident dataset.

Total canonical incidents: {total:,}

The dataset contains structured incident attributes and derived resolution-time measurements.

## Important interpretation

The following statistics describe the observed dataset. They do not establish causal relationships or universal ITSM benchmarks.

Individual incident identifiers and personal information are not included in this article.

## Contact type distribution

{distribution_table(data["contact_type"], total)}

## Impact distribution

{distribution_table(data["impact"], total)}

## Urgency distribution

{distribution_table(data["urgency"], total)}
"""

    documents["incident_category_distribution.md"] = f"""# ITSM Incident Category Distribution

## Overview

The canonical incident dataset contains {total:,} incidents.

The following table shows the number and percentage of incidents in each recorded category.

{distribution_table(data["category"], total)}

## Interpretation

Incident categories are not evenly distributed. A small number of categories account for a substantial portion of the recorded incidents.

Category labels are retained exactly as provided by the dataset. Their business meanings should not be inferred without an authoritative category mapping.

## Data limitations

Categories with small sample sizes may not support reliable statistical conclusions. Category frequencies alone do not measure incident severity, operational importance, or resolution quality.
"""

    return documents


def main():

    parser = argparse.ArgumentParser(
        description="Generate aggregate ITSM knowledge documents."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT
    )

    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(
            f"Input dataset not found: {args.input}"
        )

    data = pd.read_csv(args.input)

    required_columns = [
        "number",
        "contact_type",
        "impact",
        "urgency",
        "category",
    ]

    missing = set(required_columns) - set(data.columns)

    if missing:
        raise ValueError(
            f"Required columns missing: {sorted(missing)}"
        )

    data = data.dropna(subset=required_columns).copy()

    args.output.mkdir(parents=True, exist_ok=True)

    documents = generate_documents(data)

    for filename, content in documents.items():

        output_path = args.output / filename

        output_path.write_text(
            content.strip() + "\n",
            encoding="utf-8"
        )

        print(
            f"[GENERATED] {filename} "
            f"({len(content)} characters)"
        )

    print("\n========== KNOWLEDGE GENERATION SUMMARY ==========")
    print(f"Incidents analyzed: {len(data):,}")
    print(f"Documents generated: {len(documents)}")
    print(f"Output directory: {args.output}")


if __name__ == "__main__":
    main()
