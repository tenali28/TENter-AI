
from pathlib import Path

import pandas as pd

from sklearn.model_selection import train_test_split


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "incidents.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "training"
)

FEATURE_COLUMNS = [
    "contact_type",
    "location",
    "impact",
    "urgency",
    "opened_hour",
    "opened_day_of_week",
    "opened_month",
    "opened_is_weekend"
]

MIN_CATEGORY_SAMPLES = 20
TEST_SIZE = 0.20
RANDOM_STATE = 42


def prepare_training_data():

    df = pd.read_csv(DATASET_PATH)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\n========== CLASSIFICATION DATA ==========")

    classification_df = df.dropna(
        subset=["category"]
    ).copy()

    category_counts = (
        classification_df["category"].value_counts()
    )

    valid_categories = category_counts[
        category_counts >= MIN_CATEGORY_SAMPLES
    ].index

    excluded_categories = category_counts[
        category_counts < MIN_CATEGORY_SAMPLES
    ]

    excluded_records = int(excluded_categories.sum())

    classification_df = classification_df[
        classification_df["category"].isin(valid_categories)
    ]

    classification_df = classification_df[
        ["number"] + FEATURE_COLUMNS + ["category"]
    ]

    train_class, test_class = train_test_split(
        classification_df,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=classification_df["category"]
    )

    train_class.to_csv(
        OUTPUT_DIR / "classification_train.csv",
        index=False
    )

    test_class.to_csv(
        OUTPUT_DIR / "classification_test.csv",
        index=False
    )

    excluded_report = (
        excluded_categories
        .rename_axis("category")
        .reset_index(name="record_count")
        .sort_values("record_count")
    )

    excluded_report.to_csv(
        OUTPUT_DIR / "excluded_classification_categories.csv",
        index=False
    )

    print("Classification records:", len(classification_df))
    print("Minimum samples per category:", MIN_CATEGORY_SAMPLES)
    print("Excluded categories:", len(excluded_categories))
    print("Excluded records:", excluded_records)
    print("Training records:", len(train_class))
    print("Testing records:", len(test_class))
    print("Categories:", classification_df["category"].nunique())

    print("\n========== REGRESSION DATA ==========")

    regression_df = df.dropna(
        subset=["log_resolution_hours"]
    ).copy()

    regression_df = regression_df[
        ["number"]
        + FEATURE_COLUMNS
        + ["resolution_hours", "log_resolution_hours"]
    ]

    train_reg, test_reg = train_test_split(
        regression_df,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    train_reg.to_csv(
        OUTPUT_DIR / "regression_train.csv",
        index=False
    )

    test_reg.to_csv(
        OUTPUT_DIR / "regression_test.csv",
        index=False
    )

    print("Regression records:", len(regression_df))
    print("Training records:", len(train_reg))
    print("Testing records:", len(test_reg))

    print("\n========== TRAINING DATA PREPARATION COMPLETE ==========")


if __name__ == "__main__":
    prepare_training_data()
