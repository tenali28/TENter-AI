from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report
)
from sklearn.pipeline import Pipeline

from ai_engine.machine_learning.common.preprocessing import (
    build_preprocessor
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

TRAIN_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "training"
    / "classification_train.csv"
)

TEST_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "training"
    / "classification_test.csv"
)

MODEL_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "classification"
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

TARGET_COLUMN = "category"
MIN_LOCATION_SAMPLES = 50


def train_location_grouped():

    train_df = pd.read_csv(TRAIN_PATH)
    test_df = pd.read_csv(TEST_PATH)

    location_counts = train_df["location"].value_counts(
        dropna=True
    )

    frequent_locations = location_counts[
        location_counts >= MIN_LOCATION_SAMPLES
    ].index

    for df in [train_df, test_df]:

        df["location"] = df["location"].where(
            df["location"].isin(frequent_locations),
            "Other"
        )

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN]

    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df[TARGET_COLUMN]

    model = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=200,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1
                )
            )
        ]
    )

    print("\nTraining location-grouped Random Forest...")

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro",
        zero_division=0
    )

    weighted_f1 = f1_score(
        y_test,
        predictions,
        average="weighted",
        zero_division=0
    )

    print("\n========== LOCATION-GROUPED RESULTS ==========")

    print(f"Locations retained: {len(frequent_locations)}")
    print(f"Locations grouped: {len(location_counts) - len(frequent_locations)}")
    print(f"Accuracy: {accuracy:.4f}")
    print(f"Macro F1: {macro_f1:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}")

    print("\nClassification Report:")

    print(
        classification_report(
            y_test,
            predictions,
            zero_division=0
        )
    )

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        model,
        MODEL_DIR / "random_forest_location_grouped.joblib"
    )

    print("\nSaved location-grouped model.")
    print("\nLOCATION-GROUPED TRAINING COMPLETE.")


if __name__ == "__main__":
    train_location_grouped()