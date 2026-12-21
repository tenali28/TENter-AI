
from ai_engine.machine_learning.regression.cohort_reconstruction import (
    load_incident_events,
)

import pandas as pd


SUPPORTED_STATES = [
    "New",
    "Active",
    "Awaiting User Info",
    "Awaiting Problem",
]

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
    "sparse_period": ("2016-06-01", "2017-02-01"),
}


def build_first_event_dataset(events):

    events = events.sort_values(
        ["number", "sys_updated_at", "_source_row"],
        kind="mergesort",
        na_position="last",
    ).copy()

    first_events = (
        events.drop_duplicates(
            subset="number",
            keep="first",
        )
        .copy()
    )

    resolved_events = events.loc[
        events["incident_state"].eq("Resolved")
        & events["sys_updated_at"].notna()
    ]

    final_resolution = (
        resolved_events.groupby("number", sort=False)[
            "sys_updated_at"
        ].max()
    )

    first_events["first_event_at"] = (
        first_events["sys_updated_at"]
    )

    first_events["final_resolved_at"] = (
        first_events["number"].map(final_resolution)
    )

    first_events["remaining_hours"] = (
        first_events["final_resolved_at"]
        - first_events["first_event_at"]
    ).dt.total_seconds() / 3600

    first_events["opened_duration_hours"] = (
        first_events["final_resolved_at"]
        - first_events["opened_at"]
    ).dt.total_seconds() / 3600

    return first_events


def print_state_counts(df, title):

    print(f"\n========== {title} ==========")

    print(
        df.groupby(
            "incident_state",
            dropna=False,
        ).size().to_string()
    )


def print_split_counts(df):

    print("\n========== CHRONOLOGICAL SPLITS ==========")

    assigned_ids = set()

    for split_name, (start, end) in DATE_SPLITS.items():

        start = pd.Timestamp(start)
        end = pd.Timestamp(end)

        mask = (
            df["first_event_at"].ge(start)
            & df["first_event_at"].lt(end)
        )

        split = df.loc[mask]

        assigned_ids.update(split["number"])

        print(f"\n{split_name.upper()}")
        print("Prediction period:", start, "to", end)
        print("Records:", len(split))
        print(
            "State distribution:",
            split["incident_state"].value_counts(
                dropna=False
            ).to_dict(),
        )

    print(
        "\nOutside defined periods:",
        len(df) - len(assigned_ids),
    )


def main():

    print("\n========== LOADING RAW EVENTS ==========")

    events = load_incident_events()

    print("Raw event rows:", len(events))
    print("Unique incidents:", events["number"].nunique())

    first_events = build_first_event_dataset(events)

    print("\n========== FIRST-EVENT DATASET ==========")

    print("First-event records:", len(first_events))

    print_state_counts(
        first_events,
        "ALL FIRST-EVENT STATES",
    )

    supported = first_events.loc[
        first_events["incident_state"].isin(
            SUPPORTED_STATES
        )
    ].copy()

    print_state_counts(
        supported,
        "SUPPORTED INITIAL STATES",
    )

    print("\n========== ELIGIBILITY AUDIT ==========")

    checks = {
        "Supported initial state": supported[
            "incident_state"
        ].isin(SUPPORTED_STATES),

        "Valid first-event timestamp": supported[
            "first_event_at"
        ].notna(),

        "Valid opened timestamp": supported[
            "opened_at"
        ].notna(),

        "Final resolution available": supported[
            "final_resolved_at"
        ].notna(),

        "Category available": supported[
            "category"
        ].notna(),

        "Positive remaining time": supported[
            "remaining_hours"
        ].gt(0),

        "First event not after resolution": (
            supported["first_event_at"]
            <= supported["final_resolved_at"]
        ),
    }

    eligible = supported.copy()

    for name, mask in checks.items():

        count = int(mask.fillna(False).sum())

        print(f"{name}: {count}")

        if name != "Supported initial state":
            eligible = eligible.loc[
                mask.fillna(False)
            ].copy()

    print("\n========== FINAL ELIGIBLE COHORT ==========")

    print("Eligible incidents:", len(eligible))
    print("Unique IDs:", eligible["number"].nunique())

    print_state_counts(
        eligible,
        "ELIGIBLE STATE DISTRIBUTION",
    )

    print("\n========== FEATURE MISSINGNESS ==========")

    print(
        eligible[FEATURE_COLUMNS]
        .isna()
        .sum()
        .to_string()
    )

    print(
        "\nsys_created_at missing:",
        eligible["sys_created_at"].isna().sum(),
    )

    print("\n========== TARGET DISTRIBUTION ==========")

    print(
        eligible.groupby("incident_state")[
            "remaining_hours"
        ].agg(
            count="count",
            median="median",
            mean="mean",
            p90=lambda x: x.quantile(0.90),
            p95=lambda x: x.quantile(0.95),
            maximum="max",
        ).round(2).to_string()
    )

    print_split_counts(eligible)

    print("\nFIRST-EVENT ELIGIBILITY AUDIT COMPLETE.")


if __name__ == "__main__":
    main()
