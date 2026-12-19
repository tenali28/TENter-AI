
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SOURCE_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "30min_snapshot_dataset.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "temporal_training_30min"
)

CATEGORICAL_FEATURE_COLUMNS = [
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

NUMERICAL_FEATURE_COLUMNS = [
    "active",
    "reassignment_count",
    "sys_mod_count",
    "made_sla",
    "knowledge",
    "opened_hour",
    "opened_day_of_week",
    "opened_month",
    "opened_is_weekend",
    "snapshot_delay_minutes",
    "snapshot_age_minutes",
]

FEATURE_COLUMNS = (
    CATEGORICAL_FEATURE_COLUMNS
    + NUMERICAL_FEATURE_COLUMNS
)

TARGET_COLUMN = "remaining_resolution_hours"

METADATA_COLUMNS = [
    "number",
    "opened_at",
    "prediction_cutoff",
    "final_resolved_at",
]

DATASET_COLUMNS = (
    METADATA_COLUMNS
    + FEATURE_COLUMNS
    + [TARGET_COLUMN]
)

PERIODS = {
    "train": ("2016-02-01", "2016-04-01"),
    "validation": ("2016-04-01", "2016-05-01"),
    "test": ("2016-05-01", "2016-06-01"),
    "sparse_period": ("2016-06-01", "2017-02-01"),
}


def load_dataset():
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(
            f"Source dataset not found: {SOURCE_PATH}"
        )

    dataset = pd.read_csv(SOURCE_PATH)

    missing_columns = sorted(
        set(DATASET_COLUMNS) - set(dataset.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    for column in [
        "opened_at",
        "prediction_cutoff",
        "final_resolved_at",
    ]:
        dataset[column] = pd.to_datetime(
            dataset[column],
            errors="coerce",
        )

        if dataset[column].isna().any():
            raise ValueError(
                f"Missing or invalid timestamps in {column}."
            )

    if dataset["number"].duplicated().any():
        raise ValueError(
            "Duplicate incident numbers found."
        )

    if dataset[TARGET_COLUMN].isna().any():
        raise ValueError(
            "Missing target values found."
        )

    if (dataset[TARGET_COLUMN] <= 0).any():
        raise ValueError(
            "Non-positive remaining resolution targets found."
        )

    expected_cutoff = (
        dataset["opened_at"]
        + pd.Timedelta(minutes=30)
    )

    if not dataset["prediction_cutoff"].equals(expected_cutoff):
        raise ValueError(
            "Prediction cutoffs are not exactly 30 minutes after opening."
        )

    if (
        dataset["final_resolved_at"]
        <= dataset["prediction_cutoff"]
    ).any():
        raise ValueError(
            "Some incidents were resolved at or before prediction cutoff."
        )

    if (
        dataset["snapshot_delay_minutes"] < 0
    ).any() or (
        dataset["snapshot_age_minutes"] < 0
    ).any():
        raise ValueError(
            "Invalid snapshot timing values found."
        )

    timing_total = (
        dataset["snapshot_delay_minutes"]
        + dataset["snapshot_age_minutes"]
    )

    if not (timing_total.sub(30).abs() < 1e-8).all():
        raise ValueError(
            "Snapshot timing values do not add up to 30 minutes."
        )

    if dataset["incident_state"].astype(str).str.lower().isin(
        ["resolved", "closed"]
    ).any():
        raise ValueError(
            "Resolved or closed incidents found in prediction dataset."
        )

    return dataset


def create_temporal_splits(dataset):
    splits = {}

    for split_name, (start_date, end_date) in PERIODS.items():
        start = pd.Timestamp(start_date)
        end = pd.Timestamp(end_date)

        selected = dataset.loc[
            dataset["opened_at"].ge(start)
            & dataset["opened_at"].lt(end)
        ].copy()

        splits[split_name] = selected

    return splits


def validate_splits(splits, dataset):
    split_ids = {}

    for split_name, split_data in splits.items():
        if split_data["number"].duplicated().any():
            raise ValueError(
                f"Duplicate incidents found in {split_name}."
            )

        split_ids[split_name] = set(
            split_data["number"]
        )

    names = list(split_ids)

    for index, first_name in enumerate(names):
        for second_name in names[index + 1:]:
            overlap = (
                split_ids[first_name]
                & split_ids[second_name]
            )

            if overlap:
                raise ValueError(
                    f"Incident overlap between {first_name} "
                    f"and {second_name}: {len(overlap)}"
                )

    accounted_ids = set().union(
        *split_ids.values()
    )

    source_ids = set(dataset["number"])

    if accounted_ids != source_ids:
        missing = source_ids - accounted_ids
        extra = accounted_ids - source_ids

        raise ValueError(
            "Temporal splits do not account for the source dataset. "
            f"Missing: {len(missing)}, Extra: {len(extra)}"
        )

    if not (
        splits["train"]["opened_at"].max()
        < splits["validation"]["opened_at"].min()
    ):
        raise ValueError(
            "Training data is not strictly before validation data."
        )

    if not (
        splits["validation"]["opened_at"].max()
        < splits["test"]["opened_at"].min()
    ):
        raise ValueError(
            "Validation data is not strictly before test data."
        )


def save_splits(splits):
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    for split_name, split_data in splits.items():
        output_path = (
            OUTPUT_DIR
            / f"regression_30min_{split_name}.csv"
        )

        split_data[DATASET_COLUMNS].to_csv(
            output_path,
            index=False,
        )


def print_split_summary(splits, dataset):
    print("\n========== 30-MINUTE TEMPORAL DATA SPLIT ==========")
    print("Total source records:", len(dataset))

    for split_name, split_data in splits.items():
        print(f"\n{split_name.upper()}")
        print("Records:", len(split_data))

        if not split_data.empty:
            print(
                "Date range:",
                split_data["opened_at"].min(),
                "to",
                split_data["opened_at"].max(),
            )

            print(
                "Median remaining resolution hours:",
                round(
                    split_data[TARGET_COLUMN].median(),
                    2,
                ),
            )

        print(
            "Missing assignment groups:",
            split_data["assignment_group"].isna().sum(),
        )

        print(
            "Missing assigned resolvers:",
            split_data["assigned_to"].isna().sum(),
        )

    print("\n========== VALIDATION ==========")

    print(
        "Training ends before validation:",
        splits["train"]["opened_at"].max()
        < splits["validation"]["opened_at"].min(),
    )

    print(
        "Validation ends before testing:",
        splits["validation"]["opened_at"].max()
        < splits["test"]["opened_at"].min(),
    )

    total_split_records = sum(
        len(split_data)
        for split_data in splits.values()
    )

    print(
        "All records accounted for:",
        total_split_records == len(dataset),
    )

    print(
        "Feature columns:",
        len(FEATURE_COLUMNS),
    )

    print(
        "Target column:",
        TARGET_COLUMN,
    )


def prepare_training_data():
    dataset = load_dataset()

    splits = create_temporal_splits(dataset)

    validate_splits(
        splits,
        dataset,
    )

    save_splits(splits)

    print_split_summary(
        splits,
        dataset,
    )

    print(
        "\n30-minute temporal training data preparation completed."
    )


if __name__ == "__main__":
    prepare_training_data()
