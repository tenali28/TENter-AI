
from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score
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


def evaluate_model(name, model, X_test, y_test):

    predictions = model.predict(X_test)

    accuracy = accuracy_score(
        y_test,
        predictions
    )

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

    print(f"\n========== {name.upper()} RESULTS ==========")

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

    return {
        "model": name,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1
    }


def train_classification_models():

    train_df = pd.read_csv(TRAIN_PATH)
    test_df = pd.read_csv(TEST_PATH)

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df[TARGET_COLUMN]

    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df[TARGET_COLUMN]

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    models = {
        "logistic_regression": LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=42
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1
        )
    }

    results = []

    for name, estimator in models.items():

        print(f"\nTraining {name}...")

        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", estimator)
            ]
        )

        pipeline.fit(
            X_train,
            y_train
        )

        results.append(
            evaluate_model(
                name,
                pipeline,
                X_test,
                y_test
            )
        )

        joblib.dump(
            pipeline,
            MODEL_DIR / f"{name}.joblib"
        )

        print(f"Saved model: {name}.joblib")

    results_df = pd.DataFrame(results)

    results_df.to_csv(
        MODEL_DIR / "model_comparison.csv",
        index=False
    )

    print("\n========== MODEL COMPARISON ==========")
    print(results_df.to_string(index=False))

    print("\nCLASSIFICATION TRAINING COMPLETE.")


if __name__ == "__main__":
    train_classification_models()
