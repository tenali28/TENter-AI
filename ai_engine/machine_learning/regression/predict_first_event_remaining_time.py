
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import joblib
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_DIR = (
    PROJECT_ROOT
    / "artifacts"
    / "machine_learning"
    / "first_event_remaining_time"
)

CONFIG_PATH = MODEL_DIR / "model_configuration.joblib"

REQUIRED_FEATURES = [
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


@lru_cache(maxsize=1)
def load_model_artifacts():
    """Load the selected model and its saved configuration."""

    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            f"Model configuration not found: {CONFIG_PATH}"
        )

    config = joblib.load(CONFIG_PATH)

    model = config.get("model")
    features = config.get("features")
    target_type = config.get("target_type")
    model_name = config.get("model_name")

    if model is None:
        raise ValueError("Saved configuration does not contain a model.")

    if features != REQUIRED_FEATURES:
        raise ValueError(
            "Saved model features do not match the expected feature list."
        )

    if target_type != "log":
        raise ValueError(
            f"Unsupported target type: {target_type}"
        )

    return model, config


def validate_incident(incident: Mapping[str, Any]) -> None:
    """Check that all required first-event features are provided."""

    if not isinstance(incident, Mapping):
        raise TypeError("Incident input must be a dictionary-like object.")

    missing_features = [
        feature
        for feature in REQUIRED_FEATURES
        if feature not in incident
    ]

    if missing_features:
        raise ValueError(
            "Missing required incident features: "
            + ", ".join(missing_features)
        )


def predict_remaining_time(incident: Mapping[str, Any]) -> dict:
    """
    Predict remaining incident resolution time in hours.

    The model predicts log1p(remaining_hours), so the prediction
    is converted back using expm1().
    """

    validate_incident(incident)

    model, config = load_model_artifacts()

    input_data = pd.DataFrame(
        [
            {
                feature: incident[feature]
                for feature in REQUIRED_FEATURES
            }
        ],
        columns=REQUIRED_FEATURES,
    )

    log_prediction = float(model.predict(input_data)[0])

    if not np.isfinite(log_prediction):
        raise ValueError("Model produced a non-finite prediction.")

    remaining_hours = float(np.expm1(log_prediction))

    if not np.isfinite(remaining_hours):
        raise ValueError("Converted prediction is not finite.")

    remaining_hours = max(0.0, remaining_hours)

    return {
        "incident_number": incident.get("number"),
        "predicted_remaining_hours": round(remaining_hours, 2),
        "prediction_unit": "hours",
        "model_name": config["model_name"],
    }


def predict_remaining_times(incidents: list[Mapping[str, Any]]) -> list[dict]:
    """Predict remaining resolution time for multiple incidents."""

    if not isinstance(incidents, list):
        raise TypeError("Incidents must be provided as a list.")

    if not incidents:
        return []

    for incident in incidents:
        validate_incident(incident)

    model, config = load_model_artifacts()

    input_data = pd.DataFrame(
        [
            {
                feature: incident[feature]
                for feature in REQUIRED_FEATURES
            }
            for incident in incidents
        ],
        columns=REQUIRED_FEATURES,
    )

    log_predictions = model.predict(input_data)

    results = []

    for incident, log_prediction in zip(incidents, log_predictions):
        log_prediction = float(log_prediction)

        if not np.isfinite(log_prediction):
            raise ValueError("Model produced a non-finite prediction.")

        remaining_hours = float(np.expm1(log_prediction))

        if not np.isfinite(remaining_hours):
            raise ValueError("Converted prediction is not finite.")

        remaining_hours = max(0.0, remaining_hours)

        results.append(
            {
                "incident_number": incident.get("number"),
                "predicted_remaining_hours": round(remaining_hours, 2),
                "prediction_unit": "hours",
                "model_name": config["model_name"],
            }
        )

    return results
