
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from ai_engine.machine_learning.regression.predict_first_event_remaining_time import (
    predict_remaining_time,
)


router = APIRouter(
    prefix="/demo/incidents",
    tags=["Public Demo - Incident Analytics"],
)


class DemoIncidentRequest(BaseModel):
    number: str = Field(min_length=1, max_length=50)

    incident_state: str = Field(min_length=1, max_length=100)
    contact_type: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=200)
    impact: str = Field(min_length=1, max_length=100)
    urgency: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=150)
    subcategory: str = Field(min_length=1, max_length=150)
    priority: str = Field(min_length=1, max_length=100)
    assignment_group: str = Field(min_length=1, max_length=200)
    assigned_to: str = Field(min_length=1, max_length=200)


@router.post("/predict")
def predict_demo_incident(payload: DemoIncidentRequest):
    """Predict remaining resolution time for a demo incident."""

    try:
        result = predict_remaining_time(
            payload.model_dump()
        )

        return {
            "message": "Incident prediction completed successfully.",
            "source": "trained_ml_model",
            **result,
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )
