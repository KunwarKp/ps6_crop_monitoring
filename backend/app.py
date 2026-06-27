import sys
import os
import pandas as pd
import json
from flask import Flask, jsonify, request

# Resolve directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")

# Import inference
try:
    from backend.inference import predict_crop_and_irrigation
except ImportError:
    # If run directly as python app.py inside backend/
    sys.path.append(os.path.dirname(BASE_DIR))
    from backend.inference import predict_crop_and_irrigation

@app.route("/")
def index():
    return app.send_static_file("index.html")

@app.route("/api/farms")
def get_farms():
    geojson_path = os.path.join(BASE_DIR, "data", "farms.geojson")
    try:
        if not os.path.exists(geojson_path):
            return jsonify({"error": "Farms geojson file not found."}), 500
        with open(geojson_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/time_series/<farm_id>")
def get_time_series(farm_id):
    csv_path = os.path.join(BASE_DIR, "data", "time_series.csv")
    try:
        if not os.path.exists(csv_path):
            return jsonify({"error": "Time series data file not found."}), 500
        
        df = pd.read_csv(csv_path)
        farm_df = df[df["farm_id"] == farm_id]
        if farm_df.empty:
            return jsonify({"error": f"Farm {farm_id} not found"}), 404
        
        # Sort chronologically (CSV months: 2025-07 to 2026-06)
        farm_df = farm_df.sort_values(by="month")
        
        data = farm_df.to_dict(orient="records")
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/advisory/<farm_id>")
def get_advisory(farm_id):
    csv_path = os.path.join(BASE_DIR, "data", "time_series.csv")
    try:
        if not os.path.exists(csv_path):
            return jsonify({"error": "Time series data file not found."}), 500
        
        df = pd.read_csv(csv_path)
        farm_df = df[df["farm_id"] == farm_id]
        if farm_df.empty:
            return jsonify({"error": f"Farm {farm_id} not found"}), 404
        
        # Sort chronologically
        farm_df = farm_df.sort_values(by="month")
        
        # Extract 12-month history
        ndvi_history = farm_df["ndvi"].tolist()
        ndwi_history = farm_df["ndwi"].tolist()
        soil_moisture_history = farm_df["soil_moisture"].tolist()
        
        if len(ndvi_history) != 12 or len(ndwi_history) != 12:
            return jsonify({"error": f"Farm {farm_id} must have exactly 12 months of historical data."}), 400
        
        # Extract query parameters
        month = request.args.get("month")
        soil_moisture = request.args.get("soil_moisture")
        temperature = request.args.get("temperature")
        rain_forecasted = request.args.get("rain_forecasted")
        
        # Default to June 2026 if month is not specified
        if not month:
            month = "2026-06"
            
        # Find matching row for defaults
        row = farm_df[farm_df["month"] == month]
        if row.empty:
            # Fallback to the latest month in data
            row = farm_df.tail(1)
            if not row.empty:
                month = row["month"].values[0]
        
        # Fill missing parameters from the row
        if soil_moisture is None:
            soil_moisture = float(row["soil_moisture"].values[0]) if not row.empty else 0.45
        else:
            soil_moisture = float(soil_moisture)
            
        if temperature is None:
            temperature = float(row["temperature"].values[0]) if not row.empty else 30.0
        else:
            temperature = float(temperature)
            
        # Extract precip from data row for water balance calculation
        precip = float(row["precipitation"].values[0]) if not row.empty else 0.0
        
        if rain_forecasted is None:
            rain_forecasted = 1 if precip > 40.0 else 0
        else:
            rain_forecasted = int(rain_forecasted)
            
        # Run prediction
        result = predict_crop_and_irrigation(
            ndvi_history=ndvi_history,
            ndwi_history=ndwi_history,
            current_month=month,
            soil_moisture=soil_moisture,
            temperature=temperature,
            rain_forecasted=rain_forecasted,
            precipitation=precip,
            soil_moisture_history=soil_moisture_history
        )
        
        # Add the inputs back to the response for front-end verification
        result["inputs"] = {
            "month": month,
            "soil_moisture": soil_moisture,
            "temperature": temperature,
            "rain_forecasted": rain_forecasted,
            "precipitation": precip
        }
        
        # Load computed LISS-IV metadata if available
        liss4_path = os.path.join(BASE_DIR, "data", "liss4_ndvi.json")
        if os.path.exists(liss4_path):
            try:
                with open(liss4_path, "r") as f:
                    liss4_data = json.load(f)
                result["liss4_data"] = liss4_data.get(farm_id)
            except Exception:
                result["liss4_data"] = None
        else:
            result["liss4_data"] = None
            
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
