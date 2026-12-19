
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
    BASE_CATEGORICAL_FEATURES,
    BASE_NUMERICAL_FEATURES,
    INCIDENT_CONTEXT_FEATURES,
    ASSIGNMENT_FEATURES,
    build_preprocessor,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "temporal_training"
)

TRAIN_PATH = DATA_DIR / "regression_train.csv"
VALIDATION_PATH = DATA_DIR / "regression_validation.csv"
TEST_PATH = DATA_DIR / "regression_test.csv"

MODEL_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "regression"
)

TARGET_COLUMN = "log_resolution_hours"

EXPERIMENTS = {
    "baseline_features": {
        "categorical": BASE_CATEGORICAL_FEATURES,
        "numerical": BASE_NUMERICAL_FEATURES,
    },
    "incident_context": {
        "categorical": (
            BASE_CATEGORICAL_FEATURES
            + INCIDENT_CONTEXT_FEATURES
        ),
        "numerical": BASE_NUMERICAL_FEATURES,
    },
    "assignment_group": {
        "categorical": (
            BASE_CATEGORICAL_FEATURES
            + INCIDENT_CONTEXT_FEATURES
            + ["assignment_group"]
        ),
        "numerical": BASE_NUMERICAL_FEATURES,
    },
    "full_initial_context": {
        "categorical": (
            BASE_CATEGORICAL_FEATURES
            + INCIDENT_CONTEXT_FEATURES
            + ASSIGNMENT_FEATURES
        ),
        "numerical": BASE_NUMERICAL_FEATURES,
    },
}


def load_split(path, split_name, required_features):
    if not path.exists():
        raise FileNotFoundError(
            f"{split_name} dataset not found: {path}"
        )

    df = pd.read_csv(path)

    required_columns = [
        "number",
        *required_features,
        "resolution_hours",
        TARGET_COLUMN,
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

    if df["number"].duplicated().any():
        raise ValueError(
            f"Duplicate incident numbers in {split_name}."
        )

    if df["number"].isna().any():
        raise ValueError(
            f"Missing incident numbers in {split_name}."
        )

    if df["resolution_hours"].isna().any():
        raise ValueError(
            f"Missing resolution durations in {split_name}."
        )

    if not np.isfinite(
        df["resolution_hours"].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            f"Invalid resolution durations in {split_name}."
        )

    if not np.isfinite(
        df[TARGET_COLUMN].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            f"Invalid target values in {split_name}."
        )

    if (df["resolution_hours"] < 0).any():
        raise ValueError(
            f"Negative resolution durations in {split_name}."
        )

    return df


def build_random_forest(categorical_features, numerical_features):
    return Pipeline(
        steps=[
            (
                "preprocessor",
                build_preprocessor(
                    categorical_features=categorical_features,
                    numerical_features=numerical_features,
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


def evaluate_model(name, model, X, y, evaluation_stage):
    log_predictions = model.predict(X)

    predictions = np.maximum(
        np.expm1(log_predictions),
        0,
    )

    actual = np.expm1(y)

    metrics = {
        "model": name,
        "stage": evaluation_stage,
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
            y,
            log_predictions,
        ),
    }

    print(
        f"\n========== {name.upper()} - "
        f"{evaluation_stage.upper()} =========="
    )
    print(f"MAE (hours): {metrics['mae_hours']:.2f}")
    print(
        "Median absolute error (hours): "
        f"{metrics['median_absolute_error_hours']:.2f}"
    )
    print(f"RMSE (hours): {metrics['rmse_hours']:.2f}")
    print(f"R2 score: {metrics['r2']:.4f}")
    print(f"Log-space MAE: {metrics['log_mae']:.4f}")

    return metrics


def validate_split_ids(train_df, validation_df, test_df=None):
    train_ids = set(train_df["number"])
    validation_ids = set(validation_df["number"])

    if train_ids & validation_ids:
        raise ValueError(
            "Incident overlap between training and validation."
        )

    if test_df is not None:
        test_ids = set(test_df["number"])

        if train_ids & test_ids:
            raise ValueError(
                "Incident overlap between training and testing."
            )

        if validation_ids & test_ids:
            raise ValueError(
                "Incident overlap between validation and testing."
            )

        print("Training/testing overlap: 0")
        print("Validation/testing overlap: 0")

    print("\n========== INCIDENT OVERLAP VALIDATION ==========")
    print("Training/validation overlap: 0")


def run_validation_experiments(train_df, validation_df):
    validation_results = []
    trained_models = {}

    y_train = train_df[TARGET_COLUMN]
    y_validation = validation_df[TARGET_COLUMN]

    print("\n========== MEDIAN BASELINE ==========")

    baseline = DummyRegressor(
        strategy="median"
    )

    baseline.fit(
        np.zeros((len(train_df), 1)),
        y_train,
    )

    baseline_results = evaluate_model(
        "median_baseline",
        baseline,
        np.zeros((len(validation_df), 1)),
        y_validation,
        "validation",
    )

    validation_results.append(baseline_results)

    print("\n========== FEATURE EXPERIMENTS ==========")

    for experiment_name, configuration in EXPERIMENTS.items():
        categorical_features = configuration["categorical"]
        numerical_features = configuration["numerical"]

        feature_columns = (
            categorical_features
            + numerical_features
        )

        print("\n--------------------------------------------")
        print("Experiment:", experiment_name)
        print("Total features:", len(feature_columns))
        print("Categorical features:", len(categorical_features))
        print("Numerical features:", len(numerical_features))
        print("--------------------------------------------")

        model = build_random_forest(
            categorical_features,
            numerical_features,
        )

        model.fit(
            train_df[feature_columns],
            y_train,
        )

        metrics = evaluate_model(
            experiment_name,
            model,
            validation_df[feature_columns],
            y_validation,
            "validation",
        )

        metrics["feature_count"] = len(feature_columns)
        metrics["categorical_feature_count"] = len(
            categorical_features
        )
        metrics["numerical_feature_count"] = len(
            numerical_features
        )

        validation_results.append(metrics)
        trained_models[experiment_name] = model

    return (
        pd.DataFrame(validation_results),
        trained_models,
    )


def train_regression_models():
    all_features = sorted(
        {
            feature
            for configuration in EXPERIMENTS.values()
            for feature in (
                configuration["categorical"]
                + configuration["numerical"]
            )
        }
    )

    train_df = load_split(
        TRAIN_PATH,
        "Training",
        all_features,
    )

    validation_df = load_split(
        VALIDATION_PATH,
        "Validation",
        all_features,
    )

    validate_split_ids(
        train_df,
        validation_df,
    )

    print("\n========== TEMPORAL REGRESSION DATA ==========")
    print("Training records:", len(train_df))
    print("Validation records:", len(validation_df))
    print("Test records: reserved until model selection")

    validation_results_df, trained_models = (
        run_validation_experiments(
            train_df,
            validation_df,
        )
    )

    selected_row = (
        validation_results_df
        .sort_values("mae_hours")
        .iloc[0]
    )

    selected_model_name = selected_row["model"]

    print("\n========== MODEL SELECTION ==========")
    print("Selected model:", selected_model_name)
    print(
        "Validation MAE:",
        f"{selected_row['mae_hours']:.2f} hours",
    )

    print("\n========== VALIDATION RANKING ==========")
    print(
        validation_results_df
        .sort_values("mae_hours")
        .to_string(index=False)
    )

    if selected_model_name == "median_baseline":
        selected_configuration = None
    else:
        selected_configuration = EXPERIMENTS[
            selected_model_name
        ]

    combined_df = pd.concat(
        [train_df, validation_df],
        ignore_index=True,
    )

    y_combined = combined_df[TARGET_COLUMN]

    print("\n========== FINAL MODEL TRAINING ==========")
    print("Final training records:", len(combined_df))

    if selected_configuration is None:
        selected_model = DummyRegressor(
            strategy="median"
        )

        selected_model.fit(
            np.zeros((len(combined_df), 1)),
            y_combined,
        )

    else:
        selected_model = build_random_forest(
            selected_configuration["categorical"],
            selected_configuration["numerical"],
        )

        selected_features = (
            selected_configuration["categorical"]
            + selected_configuration["numerical"]
        )

        selected_model.fit(
            combined_df[selected_features],
            y_combined,
        )

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        selected_model,
        MODEL_DIR / "best_regressor.joblib",
    )

    print("Saved model: best_regressor.joblib")

    median_baseline = DummyRegressor(
        strategy="median"
    )

    median_baseline.fit(
        np.zeros((len(combined_df), 1)),
        y_combined,
    )

    joblib.dump(
        median_baseline,
        MODEL_DIR / "median_baseline.joblib",
    )

    print("Saved model: median_baseline.joblib")

    validation_results_df.to_csv(
        MODEL_DIR / "validation_model_comparison.csv",
        index=False,
    )

    print("\n========== LOADING RESERVED TEST DATA ==========")

    test_df = load_split(
        TEST_PATH,
        "Testing",
        all_features,
    )

    validate_split_ids(
        train_df,
        validation_df,
        test_df,
    )

    print("Testing records:", len(test_df))

    final_results = []

    if selected_configuration is None:
        selected_test_features = np.zeros(
            (len(test_df), 1)
        )
    else:
        selected_test_features = test_df[
            selected_features
        ]

    final_results.append(
        evaluate_model(
            selected_model_name,
            selected_model,
            selected_test_features,
            test_df[TARGET_COLUMN],
            "test",
        )
    )

    final_results.append(
        evaluate_model(
            "median_baseline",
            median_baseline,
            np.zeros((len(test_df), 1)),
            test_df[TARGET_COLUMN],
            "test",
        )
    )

    test_results_df = pd.DataFrame(
        final_results
    )

    test_results_df.to_csv(
        MODEL_DIR / "test_model_comparison.csv",
        index=False,
    )

    print("\n========== FINAL TEST COMPARISON ==========")
    print(
        test_results_df.to_string(index=False)
    )

    print("\nSelected model:", selected_model_name)
    print("Model directory:", MODEL_DIR)
    print("\nTEMPORAL REGRESSION EXPERIMENTS COMPLETE.")


if __name__ == "__main__":
    train_regression_models()
