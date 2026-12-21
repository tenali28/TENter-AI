
from pathlib import Path

import numpy as np
import pandas as pd

from ai_engine.machine_learning.regression.audit_initial_cohort_eligibility import (
    build_first_event_dataset,
    SUPPORTED_STATES,
)
from ai_engine.machine_learning.regression.cohort_reconstruction import (
    load_incident_events,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "first_event_remaining_time"
)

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

DATE_SPLITS = {
    "train": ("2016-02-29", "2016-04-01"),
    "validation": ("2016-04-01", "2016-05-01"),
    "test": ("2016-05-01", "2016-06-01"),
    "sparse_period": ("2016-06-01", "2017-02-17"),
}

METADATA_COLUMNS = [
    "number",
    "opened_at",
    "first_event_at",
]

TARGET_COLUMNS = [
    "remaining_hours",
    "log_remaining_hours",
]


def build_eligible_dataset(events):

    df = build_first_event_dataset(events)

    eligible_mask = (
        df["incident_state"].isin(SUPPORTED_STATES)
        & df["first_event_at"].notna()
        & df["opened_at"].notna()
        & df["final_resolved_at"].notna()
        & df["category"].notna()
        & df["remaining_hours"].gt(0)
        & (df["first_event_at"] <= df["final_resolved_at"])
    )

    df = df.loc[eligible_mask].copy()

    missing_features = [
        column
        for column in FEATURE_COLUMNS
        if column not in df.columns
    ]

    if missing_features:
        raise ValueError(
            f"Missing required features: {missing_features}"
        )

    df["log_remaining_hours"] = np.log1p(
        df["remaining_hours"]
    )

    return df


def create_temporal_splits(df):

    splits = {}
    assigned_ids = set()

    for split_name, (start, end) in DATE_SPLITS.items():

        start = pd.Timestamp(start)
        end = pd.Timestamp(end)

        mask = (
            df["first_event_at"].ge(start)
            & df["first_event_at"].lt(end)
        )

        split = df.loc[mask].copy()

        overlap = assigned_ids.intersection(
            set(split["number"])
        )

        if overlap:
            raise ValueError(
                f"Incident overlap detected in {split_name}: "
                f"{len(overlap)} records"
            )

        assigned_ids.update(split["number"])

        splits[split_name] = split

    if len(assigned_ids) != df["number"].nunique():
        unassigned = df.loc[
            ~df["number"].isin(assigned_ids)
        ]

        raise ValueError(
            "Some eligible incidents fall outside the "
            "defined temporal periods.\n"
            f"Unassigned records: {len(unassigned)}\n"
            f"Date range: {unassigned['first_event_at'].min()} "
            f"to {unassigned['first_event_at'].max()}"
        )

    return splits


def save_splits(splits):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_columns = (
        METADATA_COLUMNS
        + FEATURE_COLUMNS
        + TARGET_COLUMNS
    )

    for split_name, split in splits.items():

        split = split.sort_values(
            "first_event_at",
            kind="mergesort",
        )

        output_path = (
            OUTPUT_DIR
            / f"regression_{split_name}.csv"
        )

        split[output_columns].to_csv(
            output_path,
            index=False,
        )

        print(f"\n{split_name.upper()}")
        print("Records:", len(split))
        print(
            "First-event range:",
            split["first_event_at"].min(),
            "to",
            split["first_event_at"].max(),
        )
        print(
            "State distribution:",
            split["incident_state"].value_counts().to_dict(),
        )
        print(
            "Median remaining hours:",
            round(split["remaining_hours"].median(), 2),
        )
        print("Saved:", output_path)


def main():

    print("\n========== LOADING INCIDENT EVENTS ==========")

    events = load_incident_events()

    print("Raw event rows:", len(events))
    print("Unique incidents:", events["number"].nunique())

    print("\n========== BUILDING FIRST-EVENT COHORT ==========")

    df = build_eligible_dataset(events)

    print("Eligible incidents:", len(df))
    print("Unique incident IDs:", df["number"].nunique())

    if df["number"].duplicated().any():
        raise ValueError("Duplicate incident IDs detected.")

    if not df["remaining_hours"].gt(0).all():
        raise ValueError("Non-positive target values detected.")

    print("\n========== TEMPORAL SPLIT CONSTRUCTION ==========")

    splits = create_temporal_splits(df)

    total_split_records = sum(
        len(split)
        for split in splits.values()
    )

    if total_split_records != len(df):
        raise ValueError(
            "Split record count does not match eligible cohort."
        )

    print("Total split records:", total_split_records)

    print("\n========== SAVING DATASETS ==========")

    save_splits(splits)

    print("\n========== DATASET BUILD COMPLETE ==========")
    print("Output directory:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
