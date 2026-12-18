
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


def prepare_incident_dataset():

    print("\n========== CANONICAL INCIDENT DATASET PREPARATION ==========")

    incidents, sorted_events = reconstruct_incidents()

    print("Raw event records:", len(sorted_events))
    print("Canonical valid incidents:", len(incidents))

    dataset = incidents[
        [
            "number",
            "contact_type",
            "location",
            "impact",
            "urgency",
            "category",
            "opened_at",
            "first_resolved_at",
            "resolution_hours",
        ]
    ].copy()

    dataset["log_resolution_hours"] = np.log1p(
        dataset["resolution_hours"]
    )

    dataset["opened_hour"] = (
        dataset["opened_at"].dt.hour
    )

    dataset["opened_day_of_week"] = (
        dataset["opened_at"].dt.day_of_week
    )

    dataset["opened_month"] = (
        dataset["opened_at"].dt.month
    )

    dataset["opened_is_weekend"] = (
        dataset["opened_day_of_week"] >= 5
    ).astype(int)

    dataset = dataset.rename(
        columns={
            "first_resolved_at": "resolved_at"
        }
    )

    dataset = dataset.drop(
        columns=[
            "opened_at",
            "resolved_at",
        ]
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    dataset.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print("\n========== DATASET VALIDATION ==========")

    print("Total records:", len(dataset))
    print("Duplicate incident IDs:", dataset["number"].duplicated().sum())
    print("Missing categories:", dataset["category"].isna().sum())
    print("Missing resolution targets:", dataset["resolution_hours"].isna().sum())
    print("Negative resolution durations:", (dataset["resolution_hours"] < 0).sum())
    print("Missing log targets:", dataset["log_resolution_hours"].isna().sum())

    print("\nProcessed dataset saved to:")
    print(OUTPUT_PATH)

    print("\nCANONICAL DATASET PREPARATION COMPLETE.")


if __name__ == "__main__":
    prepare_incident_dataset()
