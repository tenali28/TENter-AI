
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

TRAINING_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "training"
)


def validate_training_data():

    print("\n========== CLASSIFICATION VALIDATION ==========")

    train_class = pd.read_csv(
        TRAINING_DIR / "classification_train.csv"
    )

    test_class = pd.read_csv(
        TRAINING_DIR / "classification_test.csv"
    )

    overlap = set(train_class["number"]) & set(test_class["number"])

    print("Training records:", len(train_class))
    print("Testing records:", len(test_class))
    print("Overlapping incidents:", len(overlap))
    print("Training categories:", train_class["category"].nunique())
    print("Testing categories:", test_class["category"].nunique())

    print("\n========== REGRESSION VALIDATION ==========")

    train_reg = pd.read_csv(
        TRAINING_DIR / "regression_train.csv"
    )

    test_reg = pd.read_csv(
        TRAINING_DIR / "regression_test.csv"
    )

    overlap = set(train_reg["number"]) & set(test_reg["number"])

    print("Training records:", len(train_reg))
    print("Testing records:", len(test_reg))
    print("Overlapping incidents:", len(overlap))

    print(
        "Missing regression targets:",
        train_reg["log_resolution_hours"].isna().sum()
        + test_reg["log_resolution_hours"].isna().sum()
    )

    print("\n========== VALIDATION COMPLETE ==========")


if __name__ == "__main__":
    validate_training_data()
