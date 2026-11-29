# ClariFlood — Explainable Flood-Risk Prediction

ClariFlood is an academic machine-learning prototype combining
location-aware environmental data collection, flood-risk classification
and explainable artificial intelligence.

The system predicts Low, Moderate or High flood risk using XGBoost
and explains its predictions using TreeSHAP.

> IMPORTANT: The model uses synthetic training data. Predictions
> are not validated real-world flood forecasts and must not be
> used for emergency or evacuation decisions.

## Features

- Location search and geographic coordinate input
- Automatic environmental feature collection
- Manual input and correction
- Three-class flood-risk prediction
- Class probability visualization
- Local SHAP feature explanations
- SHAP waterfall visualization
- Global feature importance by risk class
- Interactive geographic map
- Historical monthly rainfall and model-risk comparison
- Input data completeness reporting
- Missing drainage density reliability warning
- Prediction history with location names and coordinates
- Saved assessment restoration
- Edit and reanalyze previous assessments
- Persistent assessment workspace
- In-app notifications
- Light and dark themes
- Clickable collapsible desktop sidebar
- Notification panel dismissal on outside clicks or Escape

## Technology stack

| Component | Technology |
|---|---|
| Machine learning | XGBoost |
| Preprocessing | scikit-learn |
| Explainability | TreeSHAP |
| Backend | FastAPI |
| Database | SQLite |
| Frontend | React and Vite |
| Maps | Leaflet and OpenStreetMap |
| Charts | Recharts |
| Geospatial processing | GeoPandas, Shapely, Rasterio, PyProj |

## Project structure

    Flood-ML/
    ├── backend/
    │   ├── app/
    │   ├── tests/
    │   └── requirements.txt
    ├── floodguard-frontend/
    ├── src/
    │   ├── geocoding.py
    │   ├── elevation.py
    │   ├── landuse.py
    │   ├── soil.py
    │   ├── drainage.py
    │   ├── storm_drain_type.py
    │   ├── rainfall.py
    │   ├── osm_client.py
    │   ├── location_features.py
    │   └── flood_prediction.py
    ├── models/
    ├── data/
    └── notebooks/

## Dataset

Urban Flood Risk Data — Global City Analysis 2025.

Source:
https://www.kaggle.com/datasets/pratyushpuri/urban-flood-risk-data-global-city-analysis-2025

The dataset is synthetic. Performance on this dataset must not
be interpreted as real-world predictive accuracy.

## Environmental data sources

| Feature | Source or method |
|---|---|
| Latitude and longitude | Nominatim or direct coordinates |
| Elevation | Open-Meteo Elevation API |
| Land use | OpenStreetMap and Overpass API |
| Soil group | HYSOGs250m raster |
| Drainage density | Mapped waterways within 1 km |
| Storm drain proximity | Nearest mapped drain |
| Storm drain type | Explicit OSM evidence or manual input |
| Historical rainfall intensity | Open-Meteo historical ERA5 data |
| Return period | User-selected scenario |

Drainage density and proximity are estimates based on available
OpenStreetMap coverage, not verified municipal drainage surveys.

Historical rainfall intensity uses maximum hourly rainfall
during 2020–2024. It is not a return-period-specific engineering
design storm.

Missing environmental information is represented as unavailable
rather than automatically replaced with zero.

## Installation

Development environment:

- Python 3.13.9
- Node.js 24.15.0
- npm 11.12.1

Compatibility with other environments has not been fully verified.

### Backend

Run from the repository root:

    python3 -m venv venv
    source venv/bin/activate
    python -m pip install -r backend/requirements.txt
    python -m uvicorn backend.app.main:app --port 8000

For Windows, activate the virtual environment using:

    venv\Scripts\activate

Backend:
http://127.0.0.1:8000

Interactive API documentation:
http://127.0.0.1:8000/docs

Optional backend configuration can be provided in backend/.env:

- CORS_ORIGINS: Comma-separated allowed frontend origins.
- DATABASE_PATH: SQLite database path.

Relative database paths are resolved from the backend directory.
The default database is backend/clariflood.db.

### Frontend

Open a separate terminal from the repository root:

    cd floodguard-frontend
    npm ci
    npm run dev

Open:
http://localhost:5173

A custom backend address can be configured using VITE_API_URL
in the frontend .env file.

## Application workflow

1. Open the Predictions page.
2. Enter a location or geographic coordinates.
3. Collect available environmental features.
4. Review and correct the collected values.
5. Select the return-period scenario.
6. Run the flood-risk prediction.
7. Review probabilities, completeness and SHAP explanations.
8. View the assessment on the Dashboard or History page.

## Model inputs

| Input | Required | Validation |
|---|---|---|
| latitude | Yes | -90 to 90 |
| longitude | Yes | -180 to 180 |
| elevation_m | Yes | Finite number |
| land_use | No | Supported category |
| soil_group | No | A, B, C or D |
| drainage_density_km_per_km2 | No | Non-negative |
| storm_drain_proximity_m | No | Non-negative |
| storm_drain_type | No | Supported category |
| historical_rainfall_intensity_mm_hr | Yes | Non-negative |
| return_period_years | Yes | At least 1 |

Supported land-use categories:

Residential, Roads, Commercial, Green, Industrial, Mixed,
Institutional, Water and Informal.

Supported storm drain categories:

CurbInlet, Manhole, GratedInlet and OpenChannel.

Missing optional features can substantially affect predictions.
A reliability warning is displayed when drainage density
is unavailable.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Backend health check |
| POST | /location-features | Collect environmental inputs |
| POST | /predict | Predict and save an assessment |
| POST | /explain | Local SHAP explanation |
| POST | /environmental-trend | Monthly environmental trend |
| GET | /feature-importance | Global SHAP importance |
| GET | /history | Retrieve saved assessments |
| DELETE | /history/{id} | Delete a saved assessment |

## Machine learning and explainability

The model uses ten original input features.

The prediction endpoint also accepts an optional location_name
for history display. This is stored as metadata and is not
used by the machine-learning model.

Location names represent user-entered location text rather
than independently verified geographic names. Older records
without a saved location name display "Not recorded".

The saved preprocessing pipeline transforms these inputs
before classification.

Class encoding:

- 0: High
- 1: Low
- 2: Medium, displayed as Moderate

Local explanations use XGBoost TreeSHAP contributions for
the predicted class.

One-hot encoded contributions are grouped back into their
original input features.

The waterfall chart represents raw model scores rather
than probabilities.

Global importance uses mean absolute SHAP contributions
across a sample of the synthetic dataset.

SHAP explains model behaviour, not physical causation.

## Historical environmental trend

The Dashboard retrieves monthly maximum hourly rainfall
for selected years from 2020 to 2024.

The model is evaluated using each month's rainfall while
holding the other assessment inputs constant.

The resulting risk series is a model sensitivity demonstration,
not a record of actual historical flood events or a future forecast.

## Testing

From the repository root with the virtual environment activated:

    python test_location_features.py
    python -m pytest backend/tests -v

Frontend production build:

    cd floodguard-frontend
    npm run build

Earlier development verification:

- Location feature collection: 7 checks passed.
- Backend, ML, SHAP and API integration: 48 checks passed.
- Live environmental data integration: 21 checks passed.

These 76 checks were completed before the latest UI review changes.

### Final regression and clean installation

Verified on November 29, 2026, using macOS on Apple Silicon:

- Backend regression tests: 64/64 passed.
- Location feature tests: 7/7 passed.
- Total automated regression tests: 71/71 passed.
- Fresh Python dependency installation: passed.
- Python dependency compatibility check: passed.
- Fresh frontend installation using npm ci: passed.
- npm audit: zero reported vulnerabilities at testing time.
- Vite production build: passed.

The clean installation was performed using an isolated copy
of the integrated working tree and a fresh virtual environment.

Non-blocking warnings remain for Starlette TestClient,
the deprecated ESLint version and frontend bundle size.

Installation from a fresh GitHub clone and compatibility
with other operating systems have not yet been verified.

## Known limitations

- Synthetic training dataset.
- No independent real-world flood validation.
- Incomplete OpenStreetMap drainage coverage.
- External data services may be slow or unavailable.
- Soil and elevation data have spatial-resolution limitations.
- Land-use and storm drain classifications are estimates.
- Missing features can substantially change predictions.
- Model confidence does not guarantee prediction reliability.
- Historical rainfall is not a return-period-specific design storm.
- The map shows assessed locations, not flood boundaries.
- Database and browser preferences are stored locally.
- Cross-platform installation has not been fully verified.

## Intended use

Academic demonstration of machine learning, geospatial feature
collection, explainable AI and full-stack integration.

Not an operational flood-warning system.
