
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "incidents.csv"
)


def validate_processed_dataset():

    df = pd.read_csv(DATASET_PATH)

    print("\n========== PROCESSED DATASET VALIDATION ==========")

    print("Total records:", len(df))
    print("Total columns:", len(df.columns))

    print("\n========== UNIQUENESS ==========")

    print("Duplicate incident IDs:", df["number"].duplicated().sum())

    print("\n========== TARGET VALIDATION ==========")

    print("Missing categories:", df["category"].isna().sum())

    print(
        "Missing resolution hours:",
        df["resolution_hours"].isna().sum()
    )

    print(
        "Negative resolution hours:",
        (df["resolution_hours"] < 0).sum()
    )

    print(
        "Missing log resolution values:",
        df["log_resolution_hours"].isna().sum()
    )

    print("\n========== FEATURE VALIDATION ==========")

    print(
        "Invalid opening hours:",
        (~df["opened_hour"].between(0, 23)).sum()
    )

    print(
        "Invalid weekdays:",
        (~df["opened_day_of_week"].between(0, 6)).sum()
    )

    print(
        "Invalid months:",
        (~df["opened_month"].between(1, 12)).sum()
    )

    print(
        "Invalid weekend values:",
        (~df["opened_is_weekend"].isin([0, 1])).sum()
    )

    print("\n========== MISSING VALUES ==========")

    print(
        df.isna()
        .sum()
        .sort_values(ascending=False)
        .to_string()
    )

    print("\n========== DATASET VALIDATION COMPLETE ==========")


if __name__ == "__main__":
    validate_processed_dataset()
