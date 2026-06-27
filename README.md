# Crop Monitoring & Irrigation Advisory Dashboard

This project contains a lightweight Flask backend and a responsive Leaflet/Chart.js frontend dashboard to monitor crop health (NDVI/NDWI) and request ML-based irrigation recommendations for farms in the Aurangabad region of Maharashtra, India.

## Project Structure
```text
ps6_crop_monitoring/
├── backend/
│   ├── app.py                # Flask Backend API
│   ├── inference.py          # Machine Learning Inference Module
│   ├── data/
│   │   ├── farms.geojson     # Spatial geometries of the farms
│   │   └── time_series.csv   # 12-month historical NDVI/NDWI and climate variables
│   └── models/
│       └── model_metrics.json# JSON evaluation metrics for ML models
├── frontend/
│   ├── index.html            # Responsive Dashboard Interface
│   ├── css/
│   │   └── style.css         # Layout styling
│   └── js/
│       ├── map.js            # Leaflet Map setup & interaction
│       └── charts.js         # Chart.js visualization & advisory execution
└── scripts/
    ├── train_ml_models.py    # Generates synthetic data, trains classifiers & saves joblib models
    └── generate_gis_data.py  # Generates base GeoJSON and CSV time series (already run)
```

## Running the Project

### 1. Install Dependencies
Make sure you have Python installed, then install the required libraries:
```bash
pip install flask pandas numpy scikit-learn joblib
```

### 2. Train the Machine Learning Models
Before running the advisory service, you must train the ML classifiers. The training script will generate synthetic data (300 farms), fit a Random Forest classifier for crop classification, and a Decision Tree classifier for irrigation advisory. It then serializes the models as joblib files:
```bash
python scripts/train_ml_models.py
```

This will output:
* `backend/models/crop_classifier.joblib`
* `backend/models/crop_label_encoder.joblib`
* `backend/models/irrigation_classifier.joblib`
* `backend/models/irrigation_stage_encoder.joblib`
* `backend/models/irrigation_advisory_encoder.joblib`

### 3. Start the Flask Server
Run the Flask server:
```bash
python backend/app.py
```

The application will be served at:
`http://localhost:5000/`

## API Endpoints
* `GET /`: Serves the dashboard UI (`index.html`).
* `GET /api/farms`: Returns the geometries and metadata of the farms.
* `GET /api/time_series/<farm_id>`: Returns the 12-month timeline data for a specific farm.
* `GET /api/advisory/<farm_id>`: Computes crop classification, derives growth stage, and executes the irrigation advisory classifier using the inputs provided via query parameters (`month`, `soil_moisture`, `temperature`, `rain_forecasted`).
