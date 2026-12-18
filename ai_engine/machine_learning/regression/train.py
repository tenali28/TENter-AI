from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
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
    / "regression_train.csv"
)

TEST_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "training"
    / "regression_test.csv"
)

MODEL_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "regression"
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

TARGET_COLUMN = "log_resolution_hours"


def evaluate_model(name, model, X_test, y_test):

    log_predictions = model.predict(X_test)

    predictions = np.expm1(log_predictions)
    actual = np.expm1(y_test)

    predictions = np.maximum(predictions, 0)

    mae = mean_absolute_error(
        actual,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predictions
        )
    )

    r2 = r2_score(
        actual,
        predictions
    )

    log_mae = mean_absolute_error(
        y_test,
        log_predictions
    )

    print(f"\n========== {name.upper()} RESULTS ==========")

    print(f"MAE (hours): {mae:.2f}")
    print(f"RMSE (hours): {rmse:.2f}")
    print(f"R2 Score: {r2:.4f}")
    print(f"Log-space MAE: {log_mae:.4f}")

    return {
        "model": name,
        "mae_hours": mae,
        "rmse_hours": rmse,
        "r2": r2,
        "log_mae": log_mae
    }


def train_regression_models():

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
        "median_baseline": DummyRegressor(
            strategy="median"
        ),
        "random_forest": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "regressor",
                    RandomForestRegressor(
                        n_estimators=200,
                        max_depth=20,
                        min_samples_leaf=5,
                        random_state=42,
                        n_jobs=-1
                    )
                )
            ]
        )
    }

    results = []

    for name, model in models.items():

        print(f"\nTraining {name}...")

        model.fit(
            X_train,
            y_train
        )

        results.append(
            evaluate_model(
                name,
                model,
                X_test,
                y_test
            )
        )

        joblib.dump(
            model,
            MODEL_DIR / f"{name}.joblib"
        )

        print(f"Saved model: {name}.joblib")

    results_df = pd.DataFrame(results)

    results_df.to_csv(
        MODEL_DIR / "model_comparison.csv",
        index=False
    )

    print("\n========== REGRESSION MODEL COMPARISON ==========")

    print(
        results_df.to_string(index=False)
    )

    print("\nREGRESSION TRAINING COMPLETE.")


if __name__ == "__main__":
    train_regression_models()