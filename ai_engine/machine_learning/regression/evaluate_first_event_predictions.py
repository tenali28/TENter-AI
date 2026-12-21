
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.metrics import (
    mean_absolute_error,
    median_absolute_error,
    mean_squared_error,
    r2_score,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "first_event_remaining_time"
)

ARTIFACT_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "first_event_remaining_time"
)

TRAIN_PATH = DATA_DIR / "regression_train.csv"
VALIDATION_PATH = DATA_DIR / "regression_validation.csv"
TEST_PATH = DATA_DIR / "regression_test.csv"
SPARSE_PATH = DATA_DIR / "regression_sparse_period.csv"

MODEL_PATH = ARTIFACT_DIR / "model_configuration.joblib"

OUTPUT_DIR = ARTIFACT_DIR / "diagnostics"

TARGET = "remaining_hours"
STATE_COLUMN = "incident_state"


def load_data():

    train_df = pd.read_csv(TRAIN_PATH)
    validation_df = pd.read_csv(VALIDATION_PATH)
    test_df = pd.read_csv(TEST_PATH)
    sparse_df = pd.read_csv(SPARSE_PATH)

    return (
        train_df,
        validation_df,
        test_df,
        sparse_df,
    )


def calculate_metrics(actual, predictions):

    actual = np.asarray(actual, dtype=float)
    predictions = np.asarray(predictions, dtype=float)

    return {
        "records": len(actual),
        "actual_median_hours": np.median(actual),
        "predicted_median_hours": np.median(predictions),
        "mae_hours": mean_absolute_error(
            actual,
            predictions,
        ),
        "median_absolute_error_hours": median_absolute_error(
            actual,
            predictions,
        ),
        "rmse_hours": np.sqrt(
            mean_squared_error(
                actual,
                predictions,
            )
        ),
        "r2": r2_score(
            actual,
            predictions,
        ),
        "log_mae": mean_absolute_error(
            np.log1p(actual),
            np.log1p(np.maximum(predictions, 0)),
        ),
    }


def evaluate_split(
    split_name,
    df,
    model,
    features,
    target_type,
    global_median,
    state_medians,
):

    actual = df[TARGET].to_numpy(dtype=float)

    model_predictions = model.predict(
        df[features]
    )

    if target_type == "log":
        model_predictions = np.expm1(
            model_predictions
        )

    model_predictions = np.maximum(
        model_predictions,
        0,
    )

    global_predictions = np.full(
        len(df),
        global_median,
    )

    state_predictions = (
        df[STATE_COLUMN]
        .map(state_medians)
        .fillna(global_median)
        .to_numpy(dtype=float)
    )

    prediction_df = pd.DataFrame(
        {
            "number": df["number"],
            "incident_state": df[STATE_COLUMN],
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

    prediction_df["model_error_direction"] = np.where(
        model_predictions > actual,
        "overprediction",
        "underprediction",
    )

    print(
        f"\n========== {split_name.upper()} OVERALL =========="
    )

    overall_results = []

    for name, predictions in [
        ("model", model_predictions),
        ("global_median_baseline", global_predictions),
        ("state_median_baseline", state_predictions),
    ]:

        metrics = calculate_metrics(
            actual,
            predictions,
        )

        metrics["model"] = name
        metrics["split"] = split_name

        overall_results.append(metrics)

        print(f"\n{name}")

        for key, value in metrics.items():

            if key in ["model", "split"]:
                continue

            if isinstance(value, (int, np.integer)):
                print(f"{key}: {value}")

            else:
                print(f"{key}: {value:.4f}")

    state_results = []

    print(
        f"\n========== {split_name.upper()} BY INCIDENT STATE =========="
    )

    for state, group in prediction_df.groupby(
        STATE_COLUMN,
        dropna=False,
    ):

        state_actual = group[
            "actual_remaining_hours"
        ].to_numpy()

        print(f"\nIncident state: {state}")
        print("Records:", len(group))

        for model_name, prediction_column in [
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

            predictions = group[
                prediction_column
            ].to_numpy()

            metrics = calculate_metrics(
                state_actual,
                predictions,
            )

            metrics["split"] = split_name
            metrics["incident_state"] = state
            metrics["model"] = model_name

            state_results.append(metrics)

            print(
                f"{model_name} MAE: "
                f"{metrics['mae_hours']:.2f} hours"
            )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    prediction_path = (
        OUTPUT_DIR
        / f"{split_name}_predictions.csv"
    )

    prediction_df.to_csv(
        prediction_path,
        index=False,
    )

    print("\nSaved predictions:", prediction_path)

    return (
        pd.DataFrame(overall_results),
        pd.DataFrame(state_results),
    )


def main():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model configuration not found: {MODEL_PATH}"
        )

    configuration = joblib.load(MODEL_PATH)

    model = configuration["model"]
    features = configuration["features"]
    target_type = configuration["target_type"]

    print("\n========== LOADED MODEL ==========")

    print("Model:", configuration["model_name"])
    print("Target type:", target_type)
    print("Features:", features)

    (
        train_df,
        validation_df,
        test_df,
        sparse_df,
    ) = load_data()

    combined_df = pd.concat(
        [train_df, validation_df],
        ignore_index=True,
    )

    global_median = combined_df[TARGET].median()

    state_medians = (
        combined_df
        .groupby(STATE_COLUMN)[TARGET]
        .median()
        .to_dict()
    )

    print("\n========== BASELINE VALUES ==========")

    print(
        "Global training median:",
        f"{global_median:.2f} hours",
    )

    print("\nState-specific training medians:")

    for state, median in state_medians.items():

        print(
            f"{state}: {median:.2f} hours"
        )

    all_overall_results = []
    all_state_results = []

    for split_name, df in [
        ("test", test_df),
        ("sparse_period", sparse_df),
    ]:

        overall, by_state = evaluate_split(
            split_name,
            df,
            model,
            features,
            target_type,
            global_median,
            state_medians,
        )

        all_overall_results.append(overall)
        all_state_results.append(by_state)

    overall_df = pd.concat(
        all_overall_results,
        ignore_index=True,
    )

    state_df = pd.concat(
        all_state_results,
        ignore_index=True,
    )

    overall_path = (
        OUTPUT_DIR
        / "overall_model_diagnostics.csv"
    )

    state_path = (
        OUTPUT_DIR
        / "state_wise_model_diagnostics.csv"
    )

    overall_df.to_csv(
        overall_path,
        index=False,
    )

    state_df.to_csv(
        state_path,
        index=False,
    )

    print("\n========== DIAGNOSTIC FILES ==========")

    print("Overall:", overall_path)
    print("State-wise:", state_path)

    print("\nSTATE-WISE EVALUATION COMPLETE.")


if __name__ == "__main__":
    main()
