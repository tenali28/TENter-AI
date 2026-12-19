
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


BASE_CATEGORICAL_FEATURES = [
    "contact_type",
    "location",
    "impact",
    "urgency",
]

BASE_NUMERICAL_FEATURES = [
    "opened_hour",
    "opened_day_of_week",
    "opened_month",
    "opened_is_weekend",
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


def build_preprocessor(
    categorical_features=None,
    numerical_features=None,
):
    if categorical_features is None:
        categorical_features = BASE_CATEGORICAL_FEATURES

    if numerical_features is None:
        numerical_features = BASE_NUMERICAL_FEATURES

    categorical_features = list(categorical_features)
    numerical_features = list(numerical_features)

    if not categorical_features and not numerical_features:
        raise ValueError(
            "At least one feature must be provided."
        )

    if set(categorical_features) & set(numerical_features):
        raise ValueError(
            "A feature cannot be both categorical and numerical."
        )

    transformers = []

    if categorical_features:
        categorical_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="constant",
                        fill_value="Missing",
                    ),
                ),
                (
                    "encoder",
                    OneHotEncoder(
                        handle_unknown="ignore",
                    ),
                ),
            ]
        )

        transformers.append(
            (
                "categorical",
                categorical_pipeline,
                categorical_features,
            )
        )

    if numerical_features:
        numerical_pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(
                        strategy="median",
                    ),
                ),
                (
                    "scaler",
                    StandardScaler(),
                ),
            ]
        )

        transformers.append(
            (
                "numerical",
                numerical_pipeline,
                numerical_features,
            )
        )

    return ColumnTransformer(
        transformers=transformers,
        remainder="drop",
    )
