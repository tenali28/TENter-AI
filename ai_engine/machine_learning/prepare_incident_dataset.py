
from pathlib import Path

import numpy as np
import pandas as pd

from ai_engine.machine_learning.regression.cohort_reconstruction import (
    reconstruct_incidents,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "incidents.csv"
)

INCIDENT_COLUMNS = [
    "number",
    "contact_type",
    "location",
    "impact",
    "urgency",
    "category",
    "subcategory",
    "priority",
    "assignment_group",
    "assigned_to",
    "opened_at",
    "final_resolved_at",
    "first_resolved_at",
    "resolution_hours",
]


def validate_dataset(dataset):
    if dataset.empty:
        raise ValueError("Incident dataset is empty.")

    if dataset["number"].isna().any():
        raise ValueError("Missing incident numbers found.")

    if dataset["number"].duplicated().any():
        raise ValueError("Duplicate incident numbers found.")

    for column in [
        "opened_at",
        "final_resolved_at",
        "first_resolved_at",
    ]:
        dataset[column] = pd.to_datetime(
            dataset[column],
            errors="coerce",
        )

    for column in ["opened_at", "final_resolved_at"]:
        if dataset[column].isna().any():
            raise ValueError(
                f"Missing or invalid timestamps in {column}."
            )

    if dataset["resolution_hours"].isna().any():
        raise ValueError("Missing resolution durations found.")

    durations = dataset["resolution_hours"].to_numpy(dtype=float)

    if not np.isfinite(durations).all():
        raise ValueError("Non-finite resolution durations found.")

    if (durations < 0).any():
        raise ValueError("Negative resolution durations found.")

    if (
        dataset["final_resolved_at"] <= dataset["opened_at"]
    ).any():
        raise ValueError(
            "Final resolution must occur after incident opening."
        )

    calculated_durations = (
        dataset["final_resolved_at"] - dataset["opened_at"]
    ).dt.total_seconds() / 3600

    duration_difference = (
        calculated_durations - dataset["resolution_hours"]
    ).abs()

    if (duration_difference > 1e-6).any():
        raise ValueError(
            "Resolution durations do not match retained timestamps."
        )

    return dataset


def prepare_incident_dataset():
    incidents, _ = reconstruct_incidents()

    missing_columns = [
        column
        for column in INCIDENT_COLUMNS
        if column not in incidents.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required incident columns are missing: {missing_columns}"
        )

    dataset = incidents[INCIDENT_COLUMNS].copy()
    dataset = validate_dataset(dataset)

    dataset["log_resolution_hours"] = np.log1p(
        dataset["resolution_hours"]
    )

    if not np.isfinite(
        dataset["log_resolution_hours"].to_numpy(dtype=float)
    ).all():
        raise ValueError("Invalid log-transformed resolution targets.")

    dataset["opened_hour"] = dataset["opened_at"].dt.hour
    dataset["opened_day_of_week"] = (
        dataset["opened_at"].dt.day_of_week
    )
    dataset["opened_month"] = dataset["opened_at"].dt.month

    dataset["opened_is_weekend"] = (
        dataset["opened_day_of_week"] >= 5
    ).astype(int)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    dataset.to_csv(OUTPUT_PATH, index=False)

    print("\n========== INCIDENT DATASET PREPARATION ==========")
    print("Total incidents:", len(dataset))
    print("Output:", OUTPUT_PATH)

    print("\n========== VALIDATION ==========")
    print("Missing incident numbers: 0")
    print("Duplicate incident numbers: 0")
    print("Invalid timestamps: 0")
    print("Invalid resolution durations: 0")
    print("Timestamp/duration consistency: passed")

    print("\n========== RETAINED TIMESTAMPS ==========")
    print("Opened timestamps:", dataset["opened_at"].notna().sum())
    print(
        "Final resolution timestamps:",
        dataset["final_resolved_at"].notna().sum(),
    )

    print("\n========== FEATURE AVAILABILITY ==========")

    for column in [
        "category",
        "subcategory",
        "priority",
        "assignment_group",
        "assigned_to",
    ]:
        print(
            f"{column}: "
            f"{dataset[column].notna().sum()} available, "
            f"{dataset[column].isna().sum()} missing, "
            f"{dataset[column].nunique()} unique"
        )

    print("\n========== TARGET SUMMARY ==========")
    print(
        dataset["resolution_hours"]
        .describe()
        .round(2)
        .to_string()
    )

    print("\n========== MONTHLY DISTRIBUTION ==========")
    print(
        dataset.groupby(
            dataset["opened_at"].dt.to_period("M")
        ).size().to_string()
    )

    print("\n========== DATASET COLUMNS ==========")
    print(dataset.columns.tolist())

    print("\nDataset preparation completed.")


if __name__ == "__main__":
    prepare_incident_dataset()
