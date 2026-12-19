
from pathlib import Path

import numpy as np
import pandas as pd

from ai_engine.machine_learning.regression.cohort_reconstruction import (
    load_incident_events,
    reconstruct_incidents,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

OUTPUT_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
)

OUTPUT_PATH = OUTPUT_DIR / "30min_snapshot_dataset.csv"

CATEGORICAL_FEATURES = [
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

NUMERICAL_SNAPSHOT_FEATURES = [
    "active",
    "reassignment_count",
    "sys_mod_count",
    "made_sla",
    "knowledge",
]

TIME_FEATURES = [
    "opened_hour",
    "opened_day_of_week",
    "opened_month",
    "opened_is_weekend",
    "snapshot_delay_minutes",
    "snapshot_age_minutes",
]

FEATURE_COLUMNS = (
    CATEGORICAL_FEATURES
    + NUMERICAL_SNAPSHOT_FEATURES
    + TIME_FEATURES
)


def main():
    events = load_incident_events()
    incidents, sorted_events = reconstruct_incidents(events)

    event_groups = {
        number: group
        for number, group in sorted_events.groupby("number", sort=False)
    }

    records = []
    missing_snapshot = 0
    resolved_at_cutoff = 0
    invalid_target = 0

    for incident in incidents.itertuples(index=False):
        number = incident.number
        opened_at = incident.opened_at
        final_resolved_at = incident.final_resolved_at

        cutoff = opened_at + pd.Timedelta(minutes=30)

        incident_events = event_groups.get(number)

        if incident_events is None:
            missing_snapshot += 1
            continue

        available_events = incident_events.loc[
            incident_events["sys_updated_at"].notna()
            & incident_events["sys_updated_at"].ge(opened_at)
            & incident_events["sys_updated_at"].le(cutoff)
        ]

        if available_events.empty:
            missing_snapshot += 1
            continue

        snapshot = available_events.iloc[-1]

        state = str(snapshot["incident_state"]).strip().lower()

        if state in {"resolved", "closed"}:
            resolved_at_cutoff += 1
            continue

        remaining_minutes = (
            final_resolved_at - cutoff
        ).total_seconds() / 60

        if not np.isfinite(remaining_minutes) or remaining_minutes <= 0:
            invalid_target += 1
            continue

        record = {
            "number": number,
            "opened_at": opened_at,
            "prediction_cutoff": cutoff,
            "final_resolved_at": final_resolved_at,
            "remaining_resolution_hours": remaining_minutes / 60,
        }

        for column in CATEGORICAL_FEATURES:
            record[column] = snapshot[column]

        for column in NUMERICAL_SNAPSHOT_FEATURES:
            record[column] = snapshot[column]

        snapshot_time = snapshot["sys_updated_at"]

        record["opened_hour"] = opened_at.hour
        record["opened_day_of_week"] = opened_at.dayofweek
        record["opened_month"] = opened_at.month
        record["opened_is_weekend"] = int(opened_at.dayofweek >= 5)

        record["snapshot_delay_minutes"] = (
            snapshot_time - opened_at
        ).total_seconds() / 60

        record["snapshot_age_minutes"] = (
            cutoff - snapshot_time
        ).total_seconds() / 60

        records.append(record)

    dataset = pd.DataFrame(records)

    if dataset.empty:
        raise ValueError("No eligible records were generated.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dataset.to_csv(OUTPUT_PATH, index=False)

    print("\n========== 30-MINUTE SNAPSHOT DATASET ==========")
    print(f"Original eligible incidents: {len(incidents)}")
    print(f"Missing snapshots: {missing_snapshot}")
    print(f"Resolved/closed at cutoff: {resolved_at_cutoff}")
    print(f"Invalid remaining-time targets: {invalid_target}")
    print(f"Final prediction records: {len(dataset)}")

    print("\n========== TARGET SUMMARY ==========")
    print(
        dataset["remaining_resolution_hours"]
        .describe(percentiles=[0.25, 0.50, 0.75, 0.90, 0.95, 0.99])
        .round(2)
    )

    print("\n========== SNAPSHOT FEATURE AVAILABILITY ==========")

    for column in CATEGORICAL_FEATURES + NUMERICAL_SNAPSHOT_FEATURES:
        missing = dataset[column].isna().sum()
        available = len(dataset) - missing

        print(
            f"{column}: "
            f"{available} available, "
            f"{missing} missing"
        )

    print("\n========== TEMPORAL DISTRIBUTION ==========")
    print(
        dataset["opened_at"]
        .dt.to_period("M")
        .value_counts()
        .sort_index()
        .to_string()
    )

    print("\n========== DATASET DETAILS ==========")
    print(f"Feature columns: {len(FEATURE_COLUMNS)}")
    print(f"Output: {OUTPUT_PATH}")

    print("\n30-MINUTE SNAPSHOT DATASET GENERATION COMPLETE.")


if __name__ == "__main__":
    main()
