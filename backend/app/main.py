from typing import Literal

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Prediction
from .schemas import FloodInput, FloodOutput, HistoryItem, ExplainOutput, PredictionRequest
from .predictor import predict, explain
from .config import CORS_ORIGINS
from .importance import ImportanceOutput, global_importance

Base.metadata.create_all(bind=engine)

app = FastAPI(title="ClariFlood API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict", response_model=FloodOutput)
def predict_flood(data: PredictionRequest, db: Session = Depends(get_db)):
    inputs = data.model_dump(exclude={"location_name"})
    location_name = (data.location_name or "").strip()
    try:
        result = predict(inputs)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    saved_inputs = dict(inputs)
    if location_name:
        saved_inputs["location_name"] = location_name

    db.add(Prediction(inputs=saved_inputs, **result))
    db.commit()
    return result


@app.post("/explain", response_model=ExplainOutput)
def explain_prediction(data: FloodInput):
    try:
        return explain(data.model_dump())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/history", response_model=list[HistoryItem])
def get_history(limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Prediction).order_by(Prediction.id.desc()).limit(limit).all()


@app.delete("/history/{prediction_id}")
def delete_prediction(prediction_id: int, db: Session = Depends(get_db)):
    row = db.get(Prediction, prediction_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    db.delete(row)
    db.commit()
    return {"deleted": prediction_id}



@app.get("/feature-importance", response_model=ImportanceOutput)
def feature_importance(
    risk_class: Literal["High", "Moderate", "Low"] = "High",
    sample_size: int = Query(1000, ge=50, le=5000),):
    try:
        return global_importance(risk_class, sample_size)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from pydantic import BaseModel, Field
from src.location_features import get_location_features


class LocationRequest(BaseModel):
    location: str = Field(min_length=1, max_length=300)
    rainfall_intensity_mm_hr: float | None = Field(
        default=None, gt=0
    )
    return_period_years: Literal[2, 5, 10, 25, 50, 100] = 10


@app.post("/location-features")
def collect_location_features(data: LocationRequest):
    try:
        features = get_location_features(
            data.location.strip(),
            data.rainfall_intensity_mm_hr,
            data.return_period_years
        )

        missing = [
            key for key, value in features.items()
            if value is None
        ]

        return {
            "status": "success",
            "features": features,
            "missing_features": missing,
            "features_available": len(features) - len(missing),
            "total_features": len(features),
            "data_completeness_percent": round(
                (len(features) - len(missing))
                / len(features) * 100, 2
            ),
            "disclaimer": (
                "Experimental environmental data. "
                "Not a validated flood warning system."
            )
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400, detail=str(error)
        )

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Feature collection failed: {error}"
        )


from functools import lru_cache
from src.rainfall import get_monthly_rainfall_trend


@lru_cache(maxsize=128)
def cached_monthly_rainfall(latitude, longitude, year):
    return get_monthly_rainfall_trend(
        latitude, longitude, year
    )


class TrendRequest(BaseModel):
    year: Literal[2020, 2021, 2022, 2023, 2024] = 2024
    inputs: FloodInput


@app.post("/environmental-trend")
def environmental_trend(data: TrendRequest):
    inputs = data.inputs.model_dump()

    try:
        rainfall_data = cached_monthly_rainfall(
            inputs["latitude"],
            inputs["longitude"],
            data.year
        )

        months = [
            "Jan", "Feb", "Mar", "Apr",
            "May", "Jun", "Jul", "Aug",
            "Sep", "Oct", "Nov", "Dec"
        ]

        series = []

        for record in rainfall_data:
            rainfall = record["rainfall"]
            risk = None
            risk_level = None

            if rainfall is not None:
                scenario = {
                    **inputs,
                    "historical_rainfall_intensity_mm_hr": rainfall
                }

                prediction = predict(scenario)

                risk = round(
                    prediction["probabilities"]["High"] * 100,
                    2
                )

                risk_level = prediction["risk_level"]

            series.append({
                "time": months[record["month"] - 1],
                "rainfall": rainfall,
                "risk": risk,
                "risk_level": risk_level
            })

        return {
            "year": data.year,
            "latitude": inputs["latitude"],
            "longitude": inputs["longitude"],
            "series": series,
            "months_available": sum(
                row["rainfall"] is not None
                for row in series
            ),
            "source": "Open-Meteo ERA5",
            "disclaimer": (
                "Rainfall is historical reanalysis data. "
                "Risk values are experimental model scenarios, "
                "not observed historical floods."
            )
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Environmental trend unavailable: {error}"
        )
