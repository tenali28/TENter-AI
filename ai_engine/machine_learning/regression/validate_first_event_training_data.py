
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "first_event_remaining_time"
)

EXPECTED_COUNTS = {
    "train": 8211,
    "validation": 7334,
    "test": 7056,
    "sparse_period": 250,
}

DATE_SPLITS = {
    "train": ("2016-02-29", "2016-04-01"),
    "validation": ("2016-04-01", "2016-05-01"),
    "test": ("2016-05-01", "2016-06-01"),
    "sparse_period": ("2016-06-01", "2017-02-17"),
}

FEATURE_COLUMNS = [
    "incident_state",
    "contact_type",
    "location",
    "impact",
    "urgency",
    "category",
    "subcategory",
    "priority",
    "assignment_group",
    "assigned_to",
]

REQUIRED_COLUMNS = [
    "number",
    "opened_at",
    "first_event_at",
    *FEATURE_COLUMNS,
    "remaining_hours",
    "log_remaining_hours",
]


def load_split(split_name):

    path = DATA_DIR / f"regression_{split_name}.csv"

    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}"
        )

    df = pd.read_csv(path)

    missing = [
        col
        for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{split_name}: missing columns {missing}"
        )

    for col in ["opened_at", "first_event_at"]:
        df[col] = pd.to_datetime(
            df[col],
            errors="coerce",
        )

    return df


def validate_split(split_name, df):

    print(f"\n========== {split_name.upper()} ==========")

    errors = []

    expected_count = EXPECTED_COUNTS[split_name]

    print("Records:", len(df))
    print("Expected records:", expected_count)

    if len(df) != expected_count:
        errors.append("Unexpected record count")

    if df["number"].isna().any():
        errors.append("Missing incident IDs")

    if df["number"].duplicated().any():
        errors.append("Duplicate incident IDs")

    if df["first_event_at"].isna().any():
        errors.append("Invalid first-event timestamps")

    if df["opened_at"].isna().any():
        errors.append("Invalid opening timestamps")

    if not df["remaining_hours"].gt(0).all():
        errors.append("Non-positive remaining-time targets")

    expected_log = np.log1p(df["remaining_hours"])

    if not np.allclose(
        df["log_remaining_hours"],
        expected_log,
        rtol=1e-6,
        atol=1e-8,
    ):
        errors.append("Log target mismatch")

    start, end = DATE_SPLITS[split_name]

    if not (
        df["first_event_at"].ge(pd.Timestamp(start))
        & df["first_event_at"].lt(pd.Timestamp(end))
    ).all():
        errors.append("Records outside assigned date period")

    print(
        "First-event range:",
        df["first_event_at"].min(),
        "to",
        df["first_event_at"].max(),
    )

    print(
        "State distribution:",
        df["incident_state"].value_counts().to_dict(),
    )

    print(
        "Target median:",
        round(df["remaining_hours"].median(), 2),
    )

    print(
        "Target p90:",
        round(df["remaining_hours"].quantile(0.90), 2),
    )

    print(
        "Feature missingness:",
        df[FEATURE_COLUMNS].isna().sum().to_dict(),
    )

    print("Validation errors:", errors if errors else "None")

    return errors


def main():

    print("\n========== FIRST-EVENT DATASET VALIDATION ==========")

    all_splits = {}
    all_ids = set()
    all_errors = []

    for split_name in EXPECTED_COUNTS:

        df = load_split(split_name)

        errors = validate_split(
            split_name,
            df,
        )

        all_errors.extend(
            f"{split_name}: {error}"
            for error in errors
        )

        ids = set(df["number"].dropna())

        overlap = all_ids.intersection(ids)

        if overlap:
            all_errors.append(
                f"{split_name}: {len(overlap)} overlapping incident IDs"
            )

        all_ids.update(ids)

        all_splits[split_name] = df

    total_records = sum(
        len(df)
        for df in all_splits.values()
    )

    print("\n========== CROSS-SPLIT VALIDATION ==========")

    print("Total records:", total_records)
    print("Unique incident IDs:", len(all_ids))

    if total_records != len(all_ids):
        all_errors.append(
            "Total records do not match unique incident IDs"
        )

    if total_records != 22851:
        all_errors.append(
            "Total record count does not match eligible cohort"
        )

    print("\n========== TARGET DISTRIBUTION ==========")

    for split_name, df in all_splits.items():

        print(
            split_name,
            df["remaining_hours"].describe(
                percentiles=[0.50, 0.90, 0.95, 0.99]
            ).round(2).to_dict(),
        )

    print("\n========== FINAL VALIDATION RESULT ==========")

    if all_errors:
        for error in all_errors:
            print("ERROR:", error)

        raise ValueError(
            "First-event dataset validation failed."
        )

    print("ALL DATASET VALIDATIONS PASSED.")


if __name__ == "__main__":
    main()
