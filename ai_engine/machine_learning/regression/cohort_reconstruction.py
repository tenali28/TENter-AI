
from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATASET_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "raw"
    / "incident_management"
    / "incident_event_log.csv"
)

DATE_COLUMNS = [
    "sys_created_at",
    "sys_updated_at",
    "resolved_at",
    "opened_at",
]


def load_incident_events():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    events = pd.read_csv(
        DATASET_PATH,
        na_values=["?"],
        low_memory=False,
    )

    for column in DATE_COLUMNS:
        events[column] = pd.to_datetime(
            events[column],
            dayfirst=True,
            errors="coerce",
        )

    events["_source_row"] = np.arange(len(events))

    return events


def reconstruct_incidents(events=None):
    if events is None:
        events = load_incident_events()
    else:
        events = events.copy()

    required_columns = [
        "number",
        "sys_created_at",
        "sys_updated_at",
        "opened_at",
        "resolved_at",
        "incident_state",
        "category",
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in events.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if "_source_row" not in events.columns:
        events["_source_row"] = np.arange(len(events))

    sorted_events = events.sort_values(
        [
            "number",
            "sys_updated_at",
            "_source_row",
        ],
        kind="mergesort",
        na_position="last",
    ).copy()

    resolved_events = sorted_events.loc[
        sorted_events["incident_state"].eq("Resolved")
        & sorted_events["sys_updated_at"].notna()
    ]

    resolution_dates = (
        resolved_events.groupby("number", sort=False)[
            "sys_updated_at"
        ]
        .agg(
            first_resolved_at="min",
            final_resolved_at="max",
        )
    )

    incidents = sorted_events.drop_duplicates(
        subset="number",
        keep="first",
    ).copy()

    incidents["first_resolved_at"] = (
        incidents["number"]
        .map(resolution_dates["first_resolved_at"])
    )

    incidents["final_resolved_at"] = (
        incidents["number"]
        .map(resolution_dates["final_resolved_at"])
    )

    valid_source_mask = (
        incidents["sys_created_at"].notna()
        & incidents["incident_state"].eq("New")
        & incidents["category"].notna()
        & incidents["opened_at"].notna()
        & incidents["final_resolved_at"].notna()
    )

    source_candidates = incidents.loc[
        valid_source_mask
    ].copy()

    source_candidates["resolution_minutes"] = (
        source_candidates["final_resolved_at"]
        - source_candidates["opened_at"]
    ).dt.total_seconds() / 60

    negative_duration_count = int(
        source_candidates["resolution_minutes"].lt(0).sum()
    )

    zero_duration_count = int(
        source_candidates["resolution_minutes"].eq(0).sum()
    )

    positive_duration_mask = (
        source_candidates["resolution_minutes"] > 0
    )

    incidents = source_candidates.loc[
        positive_duration_mask
    ].copy()

    incidents["resolution_hours"] = (
        incidents["resolution_minutes"] / 60
    )

    incidents["month"] = (
        incidents["opened_at"]
        .dt.to_period("M")
        .astype(str)
    )

    incidents.attrs["reconstruction_report"] = {
        "raw_event_rows": len(events),
        "unique_incidents": events["number"].nunique(),
        "source_candidates": len(source_candidates),
        "valid_incidents": len(incidents),
        "zero_duration_excluded": zero_duration_count,
        "negative_duration_excluded": negative_duration_count,
        "other_source_candidates_excluded": (
            len(source_candidates)
            - len(incidents)
            - zero_duration_count
            - negative_duration_count
        ),
    }

    return incidents, sorted_events


def main():
    print(
        "\n========== CANONICAL INCIDENT RECONSTRUCTION =========="
    )

    events = load_incident_events()

    print("Raw event rows:", len(events))
    print("Unique incident numbers:", events["number"].nunique())

    incidents, sorted_events = reconstruct_incidents(events)

    report = incidents.attrs["reconstruction_report"]

    print("\n========== RECONSTRUCTION QUALITY ==========")

    for name, value in report.items():
        print(f"{name.replace('_', ' ').title()}: {value}")

    print("\nUnique categories:", incidents["category"].nunique())

    print("\n========== MONTHLY COHORT DISTRIBUTION ==========")

    print(
        incidents.groupby("month")
        .size()
        .sort_index()
        .to_string()
    )

    print("\n========== TARGET VALIDATION ==========")

    print(
        "Final resolution timestamps:",
        incidents["final_resolved_at"].notna().sum(),
    )

    print(
        "First resolution timestamps:",
        incidents["first_resolved_at"].notna().sum(),
    )

    print(
        "Zero-duration records:",
        incidents["resolution_minutes"].eq(0).sum(),
    )

    print(
        "Negative resolution durations:",
        incidents["resolution_minutes"].lt(0).sum(),
    )

    print("\n========== RECONSTRUCTION COMPLETED ==========")


if __name__ == "__main__":
    main()
