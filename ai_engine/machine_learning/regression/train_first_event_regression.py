
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    median_absolute_error,
    r2_score,
)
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
TEST_PATH = DATA_DIR / "regression_test.csv"
SPARSE_PATH = DATA_DIR / "regression_sparse_period.csv"

MODEL_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "first_event_remaining_time"
)

RAW_TARGET = "remaining_hours"
LOG_TARGET = "log_remaining_hours"

BASE_CATEGORICAL_FEATURES = [
    "incident_state",
    "contact_type",
    "location",
    "impact",
    "urgency",
]

INCIDENT_CONTEXT_FEATURES = [
    "category",
    "subcategory",
    "priority",
]

ASSIGNMENT_FEATURES = [
    "assignment_group",
    "assigned_to",
]

EXPERIMENTS = {
    "incident_context": {
        "features": (
            BASE_CATEGORICAL_FEATURES
            + INCIDENT_CONTEXT_FEATURES
        ),
    },
    "full_initial_context": {
        "features": (
            BASE_CATEGORICAL_FEATURES
            + INCIDENT_CONTEXT_FEATURES
            + ASSIGNMENT_FEATURES
        ),
    },
}


def load_split(path, split_name):

    if not path.exists():
        raise FileNotFoundError(
            f"{split_name} dataset not found: {path}"
        )

    df = pd.read_csv(path)

    required_columns = [
        "number",
        "first_event_at",
        *BASE_CATEGORICAL_FEATURES,
        *INCIDENT_CONTEXT_FEATURES,
        *ASSIGNMENT_FEATURES,
        RAW_TARGET,
        LOG_TARGET,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{split_name} dataset is missing columns: "
            f"{missing_columns}"
        )

    if df["number"].isna().any():
        raise ValueError(
            f"Missing incident numbers in {split_name}."
        )

    if df["number"].duplicated().any():
        raise ValueError(
            f"Duplicate incident numbers in {split_name}."
        )

    for target in [RAW_TARGET, LOG_TARGET]:

        values = df[target].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(
                f"Invalid {target} values in {split_name}."
            )

    if (df[RAW_TARGET] <= 0).any():
        raise ValueError(
            f"Non-positive remaining time in {split_name}."
        )

    expected_log_target = np.log1p(
        df[RAW_TARGET].to_numpy(dtype=float)
    )

    if not np.allclose(
        expected_log_target,
        df[LOG_TARGET].to_numpy(dtype=float),
        rtol=1e-5,
        atol=1e-6,
    ):
        raise ValueError(
            f"Log target mismatch in {split_name}."
        )

    return df


def validate_split_ids(
    train_df,
    validation_df,
    test_df=None,
    sparse_df=None,
):

    train_ids = set(train_df["number"])
    validation_ids = set(validation_df["number"])

    if train_ids & validation_ids:
        raise ValueError(
            "Training/validation incident overlap detected."
        )

    if test_df is not None:

        test_ids = set(test_df["number"])

        if train_ids & test_ids:
            raise ValueError(
                "Training/testing incident overlap detected."
            )

        if validation_ids & test_ids:
            raise ValueError(
                "Validation/testing incident overlap detected."
            )

    if sparse_df is not None:

        sparse_ids = set(sparse_df["number"])

        if sparse_ids & train_ids:
            raise ValueError(
                "Training/sparse incident overlap detected."
            )

        if sparse_ids & validation_ids:
            raise ValueError(
                "Validation/sparse incident overlap detected."
            )

        if test_df is not None:
            if sparse_ids & set(test_df["number"]):
                raise ValueError(
                    "Testing/sparse incident overlap detected."
                )

    print("\n========== INCIDENT OVERLAP VALIDATION ==========")
    print("Training/validation overlap: 0")

    if test_df is not None:
        print("Training/testing overlap: 0")
        print("Validation/testing overlap: 0")

    if sparse_df is not None:
        print("Sparse-period overlap: 0")


def build_random_forest(features):

    return Pipeline(
        steps=[
            (
                "preprocessor",
                build_preprocessor(
                    categorical_features=features,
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


def evaluate_predictions(
    name,
    actual,
    predictions,
    stage,
):

    actual = np.asarray(actual, dtype=float)
    predictions = np.asarray(predictions, dtype=float)

    predictions = np.maximum(predictions, 0)

    metrics = {
        "model": name,
        "stage": stage,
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
            np.log1p(predictions),
        ),
    }

    print(
        f"\n========== {name.upper()} - "
        f"{stage.upper()} =========="
    )

    print(
        f"MAE (hours): {metrics['mae_hours']:.2f}"
    )

    print(
        "Median absolute error (hours): "
        f"{metrics['median_absolute_error_hours']:.2f}"
    )

    print(
        f"RMSE (hours): {metrics['rmse_hours']:.2f}"
    )

    print(
        f"R2 score: {metrics['r2']:.4f}"
    )

    print(
        f"Log-space MAE: {metrics['log_mae']:.4f}"
    )

    return metrics


def predict_remaining_hours(
    model,
    X,
    target_type,
):

    predictions = model.predict(X)

    if target_type == "log":

        predictions = np.expm1(predictions)

    return np.maximum(predictions, 0)


def run_validation_experiments(
    train_df,
    validation_df,
):

    results = []
    trained_models = {}

    y_train = train_df[RAW_TARGET].to_numpy()
    y_validation = validation_df[RAW_TARGET].to_numpy()

    print("\n========== MEDIAN BASELINE ==========")

    baseline = DummyRegressor(
        strategy="median"
    )

    baseline.fit(
        np.zeros((len(train_df), 1)),
        y_train,
    )

    baseline_predictions = baseline.predict(
        np.zeros((len(validation_df), 1))
    )

    baseline_metrics = evaluate_predictions(
        "median_baseline",
        y_validation,
        baseline_predictions,
        "validation",
    )

    results.append(baseline_metrics)

    print("\n========== RANDOM FOREST EXPERIMENTS ==========")

    for experiment_name, configuration in EXPERIMENTS.items():

        features = configuration["features"]

        for target_type in ["raw", "log"]:

            model_name = (
                f"{experiment_name}_{target_type}"
            )

            target_column = (
                RAW_TARGET
                if target_type == "raw"
                else LOG_TARGET
            )

            print("\n--------------------------------------------")
            print("Experiment:", model_name)
            print("Feature count:", len(features))
            print("Target:", target_column)
            print("--------------------------------------------")

            model = build_random_forest(features)

            model.fit(
                train_df[features],
                train_df[target_column],
            )

            predictions = predict_remaining_hours(
                model,
                validation_df[features],
                target_type,
            )

            metrics = evaluate_predictions(
                model_name,
                y_validation,
                predictions,
                "validation",
            )

            metrics["feature_count"] = len(features)
            metrics["target_type"] = target_type

            results.append(metrics)

            trained_models[model_name] = {
                "model": model,
                "features": features,
                "target_type": target_type,
            }

    return (
        pd.DataFrame(results),
        trained_models,
    )


def train_first_event_regression():

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    train_df = load_split(
        TRAIN_PATH,
        "Training",
    )

    validation_df = load_split(
        VALIDATION_PATH,
        "Validation",
    )

    print("\n========== FIRST-EVENT REGRESSION DATA ==========")

    print("Training records:", len(train_df))
    print("Validation records:", len(validation_df))
    print("Test records: reserved until model selection")

    print(
        "Training median remaining hours:",
        f"{train_df[RAW_TARGET].median():.2f}",
    )

    print(
        "Validation median remaining hours:",
        f"{validation_df[RAW_TARGET].median():.2f}",
    )

    print(
        "Training mean remaining hours:",
        f"{train_df[RAW_TARGET].mean():.2f}",
    )

    print(
        "Validation mean remaining hours:",
        f"{validation_df[RAW_TARGET].mean():.2f}",
    )

    validate_split_ids(
        train_df,
        validation_df,
    )

    validation_results, trained_models = (
        run_validation_experiments(
            train_df,
            validation_df,
        )
    )

    validation_results = validation_results.sort_values(
        "mae_hours"
    ).reset_index(drop=True)

    print("\n========== VALIDATION MODEL RANKING ==========")

    print(
        validation_results.to_string(index=False)
    )

    selected_row = validation_results.iloc[0]

    selected_model_name = selected_row["model"]

    print("\n========== MODEL SELECTION ==========")

    print("Selected model:", selected_model_name)

    print(
        "Validation MAE:",
        f"{selected_row['mae_hours']:.2f} hours",
    )

    combined_df = pd.concat(
        [train_df, validation_df],
        ignore_index=True,
    )

    print("\n========== FINAL MODEL TRAINING ==========")

    print(
        "Final training records:",
        len(combined_df),
    )

    if selected_model_name == "median_baseline":

        selected_model = DummyRegressor(
            strategy="median"
        )

        selected_model.fit(
            np.zeros((len(combined_df), 1)),
            combined_df[RAW_TARGET],
        )

        selected_features = None
        selected_target_type = "raw"

    else:

        selected_configuration = trained_models[
            selected_model_name
        ]

        selected_features = selected_configuration["features"]
        selected_target_type = selected_configuration["target_type"]

        target_column = (
            RAW_TARGET
            if selected_target_type == "raw"
            else LOG_TARGET
        )

        selected_model = build_random_forest(
            selected_features
        )

        selected_model.fit(
            combined_df[selected_features],
            combined_df[target_column],
        )

    joblib.dump(
        selected_model,
        MODEL_DIR / "best_first_event_regressor.joblib",
    )

    print(
        "Saved model: best_first_event_regressor.joblib"
    )

    joblib.dump(
        {
            "model": selected_model,
            "features": selected_features,
            "target_type": selected_target_type,
            "model_name": selected_model_name,
        },
        MODEL_DIR / "model_configuration.joblib",
    )

    print("Saved model configuration.")

    median_baseline = DummyRegressor(
        strategy="median"
    )

    median_baseline.fit(
        np.zeros((len(combined_df), 1)),
        combined_df[RAW_TARGET],
    )

    joblib.dump(
        median_baseline,
        MODEL_DIR / "median_baseline.joblib",
    )

    validation_results.to_csv(
        MODEL_DIR / "validation_model_comparison.csv",
        index=False,
    )

    print("\n========== RESERVED TEST EVALUATION ==========")

    test_df = load_split(
        TEST_PATH,
        "Testing",
    )

    validate_split_ids(
        train_df,
        validation_df,
        test_df,
    )

    if selected_model_name == "median_baseline":

        test_predictions = selected_model.predict(
            np.zeros((len(test_df), 1))
        )

    else:

        test_predictions = predict_remaining_hours(
            selected_model,
            test_df[selected_features],
            selected_target_type,
        )

    test_results = [
        evaluate_predictions(
            selected_model_name,
            test_df[RAW_TARGET],
            test_predictions,
            "test",
        )
    ]

    baseline_test_predictions = median_baseline.predict(
        np.zeros((len(test_df), 1))
    )

    test_results.append(
        evaluate_predictions(
            "median_baseline",
            test_df[RAW_TARGET],
            baseline_test_predictions,
            "test",
        )
    )

    test_results_df = pd.DataFrame(test_results)

    test_results_df.to_csv(
        MODEL_DIR / "test_model_comparison.csv",
        index=False,
    )

    print("\n========== SPARSE-PERIOD EVALUATION ==========")

    sparse_df = load_split(
        SPARSE_PATH,
        "Sparse period",
    )

    validate_split_ids(
        train_df,
        validation_df,
        test_df,
        sparse_df,
    )

    print("Sparse-period records:", len(sparse_df))

    if selected_model_name == "median_baseline":

        sparse_predictions = selected_model.predict(
            np.zeros((len(sparse_df), 1))
        )

    else:

        sparse_predictions = predict_remaining_hours(
            selected_model,
            sparse_df[selected_features],
            selected_target_type,
        )

    sparse_results = [
        evaluate_predictions(
            selected_model_name,
            sparse_df[RAW_TARGET],
            sparse_predictions,
            "sparse_period",
        )
    ]

    sparse_baseline_predictions = median_baseline.predict(
        np.zeros((len(sparse_df), 1))
    )

    sparse_results.append(
        evaluate_predictions(
            "median_baseline",
            sparse_df[RAW_TARGET],
            sparse_baseline_predictions,
            "sparse_period",
        )
    )

    pd.DataFrame(sparse_results).to_csv(
        MODEL_DIR / "sparse_period_model_comparison.csv",
        index=False,
    )

    print("\n========== EXPERIMENT SUMMARY ==========")

    print("Selected model:", selected_model_name)

    print(
        "Validation MAE:",
        f"{selected_row['mae_hours']:.2f} hours",
    )

    print("\nTest comparison:")

    print(
        test_results_df.to_string(index=False)
    )

    print("\nSparse-period comparison:")

    print(
        pd.DataFrame(sparse_results).to_string(index=False)
    )

    print("\nArtifact directory:", MODEL_DIR)

    print("\nFIRST-EVENT REGRESSION EXPERIMENT COMPLETE.")


if __name__ == "__main__":
    train_first_event_regression()
