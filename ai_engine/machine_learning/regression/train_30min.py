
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

from ai_engine.machine_learning.common.preprocessing import build_preprocessor


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "incident_management"
    / "temporal_training_30min"
)

ARTIFACT_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "regression"
)

TARGET = "log_remaining_resolution_hours"
RAW_TARGET = "remaining_resolution_hours"

CATEGORICAL_BASE = [
    "contact_type",
    "location",
    "impact",
    "urgency",
]

NUMERICAL_BASE = [
    "opened_hour",
    "opened_day_of_week",
    "opened_month",
    "opened_is_weekend",
    "snapshot_delay_minutes",
    "snapshot_age_minutes",
]

INCIDENT_CONTEXT = [
    "incident_state",
    "category",
    "subcategory",
    "priority",
]

ASSIGNMENT_CONTEXT = [
    "assignment_group",
    "assigned_to",
]

SNAPSHOT_NUMERICAL = [
    "active",
    "reassignment_count",
    "sys_mod_count",
    "made_sla",
    "knowledge",
]

RF_PARAMETERS = {
    "n_estimators": 200,
    "max_depth": 20,
    "min_samples_leaf": 5,
    "random_state": 42,
    "n_jobs": -1,
}

FEATURE_CONFIGURATIONS = {
    "baseline_features": {
        "categorical": CATEGORICAL_BASE,
        "numerical": NUMERICAL_BASE,
    },
    "incident_context": {
        "categorical": CATEGORICAL_BASE + INCIDENT_CONTEXT,
        "numerical": NUMERICAL_BASE,
    },
    "assignment_context": {
        "categorical": (
            CATEGORICAL_BASE
            + INCIDENT_CONTEXT
            + ASSIGNMENT_CONTEXT
        ),
        "numerical": NUMERICAL_BASE,
    },
    "full_snapshot": {
        "categorical": (
            CATEGORICAL_BASE
            + INCIDENT_CONTEXT
            + ASSIGNMENT_CONTEXT
        ),
        "numerical": NUMERICAL_BASE + SNAPSHOT_NUMERICAL,
    },
}


def load_split(name):
    path = DATA_DIR / f"regression_30min_{name}.csv"

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    data = pd.read_csv(path)

    required = {
        "number",
        RAW_TARGET,
        *CATEGORICAL_BASE,
        *NUMERICAL_BASE,
        *INCIDENT_CONTEXT,
        *ASSIGNMENT_CONTEXT,
        *SNAPSHOT_NUMERICAL,
    }

    missing = required - set(data.columns)

    if missing:
        raise ValueError(
            f"{name} dataset is missing columns: {sorted(missing)}"
        )

    if data["number"].duplicated().any():
        raise ValueError(
            f"Duplicate incidents found in {name} dataset."
        )

    if data[RAW_TARGET].isna().any() or (data[RAW_TARGET] <= 0).any():
        raise ValueError(
            f"Invalid target values found in {name} dataset."
        )

    data[TARGET] = np.log1p(data[RAW_TARGET])

    return data


def validate_splits(train, validation, test):
    print("\n========== 30-MINUTE SPLIT OVERLAP VALIDATION ==========")

    train_ids = set(train["number"])
    validation_ids = set(validation["number"])
    test_ids = set(test["number"])

    overlaps = {
        "Training/validation": train_ids & validation_ids,
        "Training/test": train_ids & test_ids,
        "Validation/test": validation_ids & test_ids,
    }

    for name, overlap in overlaps.items():
        print(f"{name} overlap: {len(overlap)}")

    if any(overlaps.values()):
        raise ValueError("Incident overlap detected between splits.")

    print("All incident splits are independent.")


def build_model(categorical, numerical):
    preprocessor = build_preprocessor(
        categorical_features=categorical,
        numerical_features=numerical,
    )

    return Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", RandomForestRegressor(**RF_PARAMETERS)),
    ])


def calculate_metrics(y_true_log, predictions_log):
    y_true_hours = np.expm1(np.asarray(y_true_log))
    predictions_hours = np.expm1(np.asarray(predictions_log))

    return {
        "MAE_hours": mean_absolute_error(
            y_true_hours,
            predictions_hours,
        ),
        "Median_AE_hours": median_absolute_error(
            y_true_hours,
            predictions_hours,
        ),
        "RMSE_hours": np.sqrt(
            mean_squared_error(
                y_true_hours,
                predictions_hours,
            )
        ),
        "R2": r2_score(
            y_true_hours,
            predictions_hours,
        ),
        "Log_MAE": mean_absolute_error(
            y_true_log,
            predictions_log,
        ),
    }


def evaluate_model(name, model, X, y):
    predictions = model.predict(X)

    return {
        "model": name,
        **calculate_metrics(
            y.to_numpy(),
            predictions,
        ),
    }


def main():
    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("\n========== 30-MINUTE SNAPSHOT REGRESSION ==========")

    train = load_split("train")
    validation = load_split("validation")
    test = load_split("test")

    print(f"Training records: {len(train)}")
    print(f"Validation records: {len(validation)}")
    print(f"Test records: {len(test)}")

    validate_splits(train, validation, test)

    y_train = train[TARGET]
    y_validation = validation[TARGET]

    validation_results = []

    print("\n========== VALIDATION EXPERIMENTS ==========")

    median_model = DummyRegressor(strategy="median")

    median_model.fit(
        np.zeros((len(y_train), 1)),
        y_train,
    )

    median_predictions = median_model.predict(
        np.zeros((len(validation), 1))
    )

    validation_results.append({
        "model": "median_baseline",
        **calculate_metrics(
            y_validation.to_numpy(),
            median_predictions,
        ),
    })

    for name, configuration in FEATURE_CONFIGURATIONS.items():
        categorical = configuration["categorical"]
        numerical = configuration["numerical"]
        features = categorical + numerical

        print(f"\nTraining: {name}")
        print(f"Categorical features: {len(categorical)}")
        print(f"Numerical features: {len(numerical)}")
        print(f"Total features: {len(features)}")

        model = build_model(
            categorical,
            numerical,
        )

        model.fit(
            train[features],
            y_train,
        )

        result = evaluate_model(
            name,
            model,
            validation[features],
            y_validation,
        )

        validation_results.append(result)

        print(
            f"Validation MAE: {result['MAE_hours']:.2f} hours"
        )
        print(
            f"Validation Median AE: "
            f"{result['Median_AE_hours']:.2f} hours"
        )
        print(f"Validation RMSE: {result['RMSE_hours']:.2f} hours")
        print(f"Validation R2: {result['R2']:.4f}")

    validation_comparison = (
        pd.DataFrame(validation_results)
        .sort_values("MAE_hours")
        .reset_index(drop=True)
    )

    validation_path = (
        ARTIFACT_DIR
        / "30min_validation_comparison.csv"
    )

    validation_comparison.to_csv(
        validation_path,
        index=False,
    )

    print("\n========== VALIDATION COMPARISON ==========")
    print(
        validation_comparison.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    selected_name = validation_comparison.iloc[0]["model"]

    if selected_name == "median_baseline":
        print(
            "\nMedian baseline performed best. "
            "No Random Forest model selected."
        )
        return

    configuration = FEATURE_CONFIGURATIONS[selected_name]

    categorical = configuration["categorical"]
    numerical = configuration["numerical"]
    selected_features = categorical + numerical

    print(f"\nSelected model: {selected_name}")

    print("\n========== FINAL TRAINING ==========")

    combined_train = pd.concat(
        [train, validation],
        ignore_index=True,
    )

    final_model = build_model(
        categorical,
        numerical,
    )

    final_model.fit(
        combined_train[selected_features],
        combined_train[TARGET],
    )

    model_path = (
        ARTIFACT_DIR
        / "30min_best_regressor.joblib"
    )

    joblib.dump(
        {
            "model": final_model,
            "model_name": selected_name,
            "features": selected_features,
            "categorical_features": categorical,
            "numerical_features": numerical,
            "target": TARGET,
            "raw_target": RAW_TARGET,
            "prediction_horizon_minutes": 30,
        },
        model_path,
    )

    print(f"Saved model: {model_path}")
    print(f"Final training records: {len(combined_train)}")

    print("\n========== FINAL TEST EVALUATION ==========")

    test_results = [
        evaluate_model(
            selected_name,
            final_model,
            test[selected_features],
            test[TARGET],
        )
    ]

    final_median_model = DummyRegressor(strategy="median")

    final_median_model.fit(
        np.zeros((len(combined_train), 1)),
        combined_train[TARGET],
    )

    median_test_predictions = final_median_model.predict(
        np.zeros((len(test), 1))
    )

    test_results.append({
        "model": "median_baseline",
        **calculate_metrics(
            test[TARGET].to_numpy(),
            median_test_predictions,
        ),
    })

    test_comparison = (
        pd.DataFrame(test_results)
        .sort_values("MAE_hours")
        .reset_index(drop=True)
    )

    test_path = (
        ARTIFACT_DIR
        / "30min_test_comparison.csv"
    )

    test_comparison.to_csv(
        test_path,
        index=False,
    )

    print(
        test_comparison.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    print(f"\nSaved validation results: {validation_path}")
    print(f"Saved test results: {test_path}")
    print("\n30-MINUTE REGRESSION EXPERIMENT COMPLETE.")


if __name__ == "__main__":
    main()
