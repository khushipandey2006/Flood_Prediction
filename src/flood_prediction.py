from pathlib import Path
from functools import lru_cache

import joblib
import pandas as pd
import numpy as np

from src.location_features import get_location_features


BASE_DIR = Path(__file__).resolve().parent.parent


CLASS_NAMES = {
    0: "High",
    1: "Low",
    2: "Medium"
}


CATEGORICAL_COLUMNS = [
    "land_use",
    "soil_group",
    "storm_drain_type"
]


NUMERICAL_COLUMNS = [
    "latitude",
    "longitude",
    "elevation_m",
    "drainage_density_km_per_km2",
    "storm_drain_proximity_m",
    "historical_rainfall_intensity_mm_hr",
    "return_period_years"
]


REQUIRED_FEATURES = [
    "latitude",
    "longitude",
    "elevation_m",
    "historical_rainfall_intensity_mm_hr",
    "return_period_years"
]


@lru_cache(maxsize=1)
def load_models():

    model = joblib.load(
        BASE_DIR / "models/xgboost_flood_model.pkl"
    )

    preprocessor = joblib.load(
        BASE_DIR / "models/flood_preprocessor.pkl"
    )

    return model, preprocessor


def predict_from_features(features):

    model, preprocessor = load_models()

    df = pd.DataFrame(
        [features],
        columns=preprocessor.feature_names_in_
    )

    # Convert categorical columns to object dtype.

    for col in CATEGORICAL_COLUMNS:

        df[col] = df[col].astype(object)

        df.loc[df[col].isna(), col] = np.nan

    # Convert numerical columns to float.
    # Missing numerical values remain NaN.

    for col in NUMERICAL_COLUMNS:

        df[col] = pd.to_numeric(
            df[col],
            errors="raise"
        ).astype(float)

        if np.isinf(df[col]).any():

            raise ValueError(
                f"Invalid numerical feature: {col}"
            )

    # Identify missing features.

    missing = [
        col for col in df.columns
        if pd.isna(df.iloc[0][col])
    ]

    available_count = len(df.columns) - len(missing)

    completeness = round(
        available_count / len(df.columns) * 100,
        2
    )

    # Convert missing values to None for JSON output.

    clean_features = {}

    for col in df.columns:

        value = df.iloc[0][col]

        if pd.isna(value):

            clean_features[col] = None

        elif isinstance(value, np.generic):

            clean_features[col] = value.item()

        else:

            clean_features[col] = value

    # Check essential features.

    missing_required = [
        col for col in REQUIRED_FEATURES
        if col in missing
    ]

    if missing_required:

        return {
            "status": "insufficient_data",
            "risk_level": None,
            "risk_probabilities": None,
            "features": clean_features,
            "missing_features": missing,
            "missing_required_features": missing_required,
            "features_available": available_count,
            "total_features": len(df.columns),
            "data_completeness_percent": completeness,
            "warning": "Essential features are unavailable."
        }

    # Validate essential numerical values.

    if not -90 <= clean_features["latitude"] <= 90:

        raise ValueError("Invalid latitude")

    if not -180 <= clean_features["longitude"] <= 180:

        raise ValueError("Invalid longitude")

    if clean_features["historical_rainfall_intensity_mm_hr"] < 0:

        raise ValueError("Invalid rainfall intensity")

    if clean_features["return_period_years"] <= 0:

        raise ValueError("Invalid return period")

    for col in [
        "drainage_density_km_per_km2",
        "storm_drain_proximity_m"
    ]:

        value = clean_features[col]

        if value is not None and value < 0:

            raise ValueError(
                f"Invalid feature: {col}"
            )

    # Transform the original 10 features into
    # the 26 features expected by XGBoost.

    transformed = preprocessor.transform(df)

    # Generate prediction.

    prediction = int(
        model.predict(transformed)[0]
    )

    probabilities = model.predict_proba(
        transformed
    )[0]

    risk_probabilities = {
        CLASS_NAMES[int(cls)]: round(
            float(prob) * 100,
            2
        )
        for cls, prob in zip(
            model.classes_,
            probabilities
        )
    }

    risk_level = CLASS_NAMES[prediction]

    # Prepare prediction warnings.

    warnings = []

    if missing:

        warnings.append(
            "Prediction generated using incomplete "
            "environmental data."
        )

    if "drainage_density_km_per_km2" in missing:

        warnings.append(
            "Drainage density is unavailable."
        )

    if "storm_drain_proximity_m" in missing:

        warnings.append(
            "Storm drain proximity is unavailable."
        )

    if "storm_drain_type" in missing:

        warnings.append(
            "Storm drain type is unavailable."
        )

    if "land_use" in missing:

        warnings.append(
            "Land use is unavailable."
        )

    if "soil_group" in missing:

        warnings.append(
            "Soil group is unavailable."
        )

    return {

        "status": "success",

        "prediction_type": (
            "experimental_incomplete"
            if missing
            else "experimental_complete"
        ),

        "risk_level": risk_level,

        "risk_probabilities": risk_probabilities,

        "features": clean_features,

        "missing_features": missing,

        "features_available": available_count,

        "total_features": len(df.columns),

        "data_completeness_percent": completeness,

        "warnings": warnings,

        "disclaimer": (
            "Model trained on synthetic data. "
            "Model probabilities are not verified "
            "real-world flood probabilities. "
            "Not a validated flood warning system."
        )
    }


def predict_flood_risk(
    location,
    rainfall_intensity_mm_hr=None,
    return_period_years=10,
    *,
    land_use_override=None,
    storm_drain_type_override=None
):

    features = get_location_features(
        location,
        rainfall_intensity_mm_hr,
        return_period_years,
        land_use_override=land_use_override,
        storm_drain_type_override=storm_drain_type_override
    )

    return predict_from_features(features)


if __name__ == "__main__":

    import json

    location = input(
        "Enter location or coordinates: "
    ).strip()

    try:

        result = predict_flood_risk(location)

        print(
            "\n====== FLOOD RISK PREDICTION ======"
        )

        print(
            json.dumps(
                result,
                indent=2,
                allow_nan=False
            )
        )

    except Exception as error:

        print("Prediction failed:", error)