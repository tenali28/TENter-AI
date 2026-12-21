
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline

from ai_engine.machine_learning.common.preprocessing import (
    build_preprocessor,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "first_event_remaining_time"
)

TRAIN_PATH = DATA_DIR / "regression_train.csv"
VALIDATION_PATH = DATA_DIR / "regression_validation.csv"

OUTPUT_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "first_event_remaining_time"
    / "diagnostics"
)

TARGET = "remaining_hours"
LOG_TARGET = "log_remaining_hours"
STATE = "incident_state"

FEATURES = [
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


def load_data(path, name):

    if not path.exists():
        raise FileNotFoundError(
            f"{name} dataset not found: {path}"
        )

    df = pd.read_csv(path)

    required = [
        "number",
        STATE,
        *FEATURES,
        TARGET,
        LOG_TARGET,
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{name} dataset missing columns: {missing}"
        )

    if df["number"].duplicated().any():
        raise ValueError(
            f"Duplicate incident numbers in {name}."
        )

    return df


def calculate_metrics(actual, predictions):

    return {
        "records": len(actual),
        "actual_median_hours": np.median(actual),
        "predicted_median_hours": np.median(predictions),
        "mae_hours": mean_absolute_error(
            actual,
            predictions,
        ),
    }


def main():

    train_df = load_data(
        TRAIN_PATH,
        "Training",
    )

    validation_df = load_data(
        VALIDATION_PATH,
        "Validation",
    )

    if set(train_df["number"]) & set(validation_df["number"]):
        raise ValueError(
            "Training/validation incident overlap detected."
        )

    print("\n========== VALIDATION STATE EXPERIMENT ==========")

    print("Training records:", len(train_df))
    print("Validation records:", len(validation_df))

    model = Pipeline(
        steps=[
            (
                "preprocessor",
                build_preprocessor(
                    categorical_features=FEATURES,
                    numerical_features=[],
                ),
            ),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=200,
                    max_depth=20,
                    min_samples_leaf=5,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    model.fit(
        train_df[FEATURES],
        train_df[LOG_TARGET],
    )

    model_predictions = np.maximum(
        np.expm1(
            model.predict(validation_df[FEATURES])
        ),
        0,
    )

    global_median = train_df[TARGET].median()

    state_medians = (
        train_df
        .groupby(STATE)[TARGET]
        .median()
        .to_dict()
    )

    global_predictions = np.full(
        len(validation_df),
        global_median,
    )

    state_predictions = (
        validation_df[STATE]
        .map(state_medians)
        .fillna(global_median)
        .to_numpy(dtype=float)
    )

    actual = validation_df[TARGET].to_numpy(
        dtype=float
    )

    prediction_df = pd.DataFrame(
        {
            "number": validation_df["number"],
            STATE: validation_df[STATE],
            "actual_remaining_hours": actual,
            "model_prediction_hours": model_predictions,
            "global_median_prediction_hours": global_predictions,
            "state_median_prediction_hours": state_predictions,
        }
    )

    prediction_df["model_absolute_error"] = np.abs(
        actual - model_predictions
    )

    prediction_df["global_baseline_absolute_error"] = np.abs(
        actual - global_predictions
    )

    prediction_df["state_baseline_absolute_error"] = np.abs(
        actual - state_predictions
    )

    print("\n========== TRAINING BASELINES ==========")

    print(
        "Global median:",
        f"{global_median:.2f} hours",
    )

    for state, median in state_medians.items():

        print(
            f"{state} median: {median:.2f} hours"
        )

    print("\n========== VALIDATION OVERALL ==========")

    overall_results = []

    for name, column in [
        ("model", "model_prediction_hours"),
        (
            "global_median_baseline",
            "global_median_prediction_hours",
        ),
        (
            "state_median_baseline",
            "state_median_prediction_hours",
        ),
    ]:

        metrics = calculate_metrics(
            actual,
            prediction_df[column].to_numpy(),
        )

        metrics["model"] = name

        overall_results.append(metrics)

        print(
            f"{name}: MAE = "
            f"{metrics['mae_hours']:.2f} hours"
        )

    print("\n========== VALIDATION BY INCIDENT STATE ==========")

    state_results = []

    for state, group in prediction_df.groupby(STATE):

        state_actual = group[
            "actual_remaining_hours"
        ].to_numpy()

        print(f"\nIncident state: {state}")
        print("Records:", len(group))

        for name, column in [
            ("model", "model_prediction_hours"),
            (
                "global_median_baseline",
                "global_median_prediction_hours",
            ),
            (
                "state_median_baseline",
                "state_median_prediction_hours",
            ),
        ]:

            metrics = calculate_metrics(
                state_actual,
                group[column].to_numpy(),
            )

            metrics["incident_state"] = state
            metrics["model"] = name

            state_results.append(metrics)

            print(
                f"{name} MAE: "
                f"{metrics['mae_hours']:.2f} hours"
            )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    prediction_df.to_csv(
        OUTPUT_DIR / "validation_state_predictions.csv",
        index=False,
    )

    pd.DataFrame(overall_results).to_csv(
        OUTPUT_DIR / "validation_state_overall.csv",
        index=False,
    )

    pd.DataFrame(state_results).to_csv(
        OUTPUT_DIR / "validation_state_wise.csv",
        index=False,
    )

    print("\n========== OUTPUTS SAVED ==========")

    print(
        OUTPUT_DIR / "validation_state_predictions.csv"
    )

    print(
        OUTPUT_DIR / "validation_state_overall.csv"
    )

    print(
        OUTPUT_DIR / "validation_state_wise.csv"
    )

    print("\nVALIDATION STATE EXPERIMENT COMPLETE.")


if __name__ == "__main__":
    main()
