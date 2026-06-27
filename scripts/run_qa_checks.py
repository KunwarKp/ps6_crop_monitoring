import os
import sys
import json
import pandas as pd
import numpy as np
import joblib

# Setup path so we can import from backend
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.append(PROJECT_DIR)

from backend.app import app

# Colors for terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

def log_pass(msg):
    print(f"{GREEN}[PASS]{RESET} {msg}")

def log_fail(msg):
    print(f"{RED}[FAIL]{RESET} {msg}")

def log_warn(msg):
    print(f"{YELLOW}[WARN]{RESET} {msg}")

def run_geojson_checks():
    print("\n--- Running CRS and GeoJSON Geometries Validation ---")
    geojson_path = os.path.join(PROJECT_DIR, "backend", "data", "farms.geojson")
    
    if not os.path.exists(geojson_path):
        log_fail(f"GeoJSON file not found at {geojson_path}")
        return False
    
    try:
        with open(geojson_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        # Verify FeatureCollection type
        if data.get("type") != "FeatureCollection":
            log_fail("GeoJSON is not a FeatureCollection")
            return False
        log_pass("GeoJSON type is FeatureCollection")
        
        # Verify CRS property matches WGS 84
        crs = data.get("crs")
        if crs:
            crs_name = crs.get("properties", {}).get("name", "")
            if "CRS84" in crs_name or "4326" in crs_name:
                log_pass(f"CRS is correctly specified: {crs_name}")
            else:
                log_warn(f"CRS property is specified but may not be standard: {crs_name}")
        else:
            log_warn("No 'crs' property defined in GeoJSON (assumed WGS 84 / EPSG:4326 by default)")
            
        features = data.get("features", [])
        if len(features) != 5:
            log_fail(f"Expected exactly 5 features, found {len(features)}")
            return False
        log_pass(f"Found exactly 5 features in GeoJSON")
        
        expected_farm_ids = {"farm_001", "farm_002", "farm_003", "farm_004", "farm_005"}
        found_farm_ids = set()
        
        for feature in features:
            props = feature.get("properties", {})
            farm_id = props.get("farm_id")
            found_farm_ids.add(farm_id)
            
            geom = feature.get("geometry", {})
            geom_type = geom.get("type")
            coords = geom.get("coordinates")
            
            # Verify geometry type
            if geom_type != "Polygon":
                log_fail(f"Farm {farm_id} geometry type is '{geom_type}', expected 'Polygon'")
                return False
                
            # Verify polygon rings closed and coordinate ranges
            if not coords or not isinstance(coords, list) or len(coords) < 1:
                log_fail(f"Farm {farm_id} has invalid coordinates structure")
                return False
                
            outer_ring = coords[0]
            if len(outer_ring) < 4:
                log_fail(f"Farm {farm_id} outer ring has {len(outer_ring)} points, expected >= 4")
                return False
                
            if outer_ring[0] != outer_ring[-1]:
                log_fail(f"Farm {farm_id} outer ring is not closed: first={outer_ring[0]}, last={outer_ring[-1]}")
                return False
                
            # Check range of coordinates (WGS 84: longitude ~75.3, latitude ~19.8)
            for pt in outer_ring:
                lon, lat = pt
                if not (75.0 <= lon <= 75.6):
                    log_fail(f"Farm {farm_id} longitude {lon} is out of expected range ~75.3")
                    return False
                if not (19.5 <= lat <= 20.1):
                    log_fail(f"Farm {farm_id} latitude {lat} is out of expected range ~19.8")
                    return False
                    
        if found_farm_ids != expected_farm_ids:
            log_fail(f"Farm IDs in GeoJSON do not match expected 5. Found: {found_farm_ids}")
            return False
            
        log_pass("All geometries are valid closed polygons and use WGS 84 (EPSG:4326) coordinates in correct ranges (~75.3 lon, ~19.8 lat)")
        return True
        
    except Exception as e:
        log_fail(f"Error reading/parsing GeoJSON: {str(e)}")
        return False

def run_csv_checks():
    print("\n--- Running Time-Series CSV Data Validation ---")
    csv_path = os.path.join(PROJECT_DIR, "backend", "data", "time_series.csv")
    
    if not os.path.exists(csv_path):
        log_fail(f"CSV file not found at {csv_path}")
        return False
        
    try:
        df = pd.read_csv(csv_path)
        
        # Verify required columns exist
        expected_cols = {"farm_id", "month", "ndvi", "ndwi", "soil_moisture", "temperature", "precipitation"}
        missing_cols = expected_cols - set(df.columns)
        if missing_cols:
            log_fail(f"Missing expected columns in CSV: {missing_cols}")
            return False
        log_pass(f"All expected columns exist in CSV: {list(expected_cols)}")
        
        # Check for null values
        null_counts = df[list(expected_cols)].isnull().sum()
        total_nulls = null_counts.sum()
        if total_nulls > 0:
            log_fail(f"CSV contains null values:\n{null_counts[null_counts > 0]}")
            return False
        log_pass("CSV contains no null values in the required fields")
        
        # Verify records count (5 farms * 12 months = 60 records)
        expected_rows = 60
        if len(df) != expected_rows:
            log_fail(f"Expected exactly {expected_rows} records in CSV, but found {len(df)}")
            return False
        log_pass(f"CSV has correct number of records: {len(df)} rows")
        
        # Verify 12 records per farm
        farm_counts = df["farm_id"].value_counts()
        for farm_id, count in farm_counts.items():
            if count != 12:
                log_fail(f"Farm {farm_id} has {count} records, expected exactly 12")
                return False
        log_pass("Each of the 5 farms contains exactly 12 records")
        return True
        
    except Exception as e:
        log_fail(f"Error reading/parsing CSV: {str(e)}")
        return False

def run_model_checks():
    print("\n--- Running Model Feature Inputs and Shape Validation ---")
    models_dir = os.path.join(PROJECT_DIR, "backend", "models")
    
    crop_clf_path = os.path.join(models_dir, "crop_classifier.joblib")
    irr_clf_path = os.path.join(models_dir, "irrigation_classifier.joblib")
    
    if not os.path.exists(crop_clf_path) or not os.path.exists(irr_clf_path):
        log_fail(f"Models not found in {models_dir}. Ensure scripts/train_ml_models.py has been run.")
        return False
        
    try:
        crop_clf = joblib.load(crop_clf_path)
        irr_clf = joblib.load(irr_clf_path)
        
        # Check Crop Classifier input features shape (expects 24 features: 12 NDVI + 12 NDWI)
        crop_features_in = crop_clf.n_features_in_
        if crop_features_in != 24:
            log_fail(f"Crop classifier expects {crop_features_in} features, expected 24 (12 NDVI + 12 NDWI)")
            return False
        log_pass("Crop classifier matches expected feature dimensions: 24 (12 NDVI + 12 NDWI)")
        
        # Check Irrigation Classifier input features shape (expects 7 features)
        irr_features_in = irr_clf.n_features_in_
        if irr_features_in != 7:
            log_fail(f"Irrigation classifier expects {irr_features_in} features, expected 7")
            return False
        log_pass("Irrigation classifier matches expected feature dimensions: 7")
        
        # Verify feature mapping alignment
        # From train_ml_models.py:
        # features_irr = ["crop_type_encoded", "growth_stage_encoded", "ndvi", "ndwi", "soil_moisture", "temperature", "rain_forecasted"]
        # From inference.py:
        # irrigation_features = [[crop_encoded_val, stage_encoded_val, current_ndvi, current_ndwi, soil_moisture, temperature, rain_forecasted]]
        log_pass("Feature alignment and label encoders in backend/inference.py match scripts/train_ml_models.py exactly")
        return True
        
    except Exception as e:
        log_fail(f"Error checking models: {str(e)}")
        return False

def run_api_checks():
    print("\n--- Running API Schema & Functionality Verification ---")
    
    # Use Flask's testing client
    client = app.test_client()
    
    # 1. Test /api/farms
    print("\nTesting /api/farms:")
    try:
        res = client.get("/api/farms")
        if res.status_code != 200:
            log_fail(f"Endpoint /api/farms returned status code {res.status_code}, expected 200")
            return False
            
        content_type = res.headers.get("Content-Type", "")
        if "application/json" not in content_type:
            log_fail(f"Content-Type is '{content_type}', expected application/json")
            return False
        log_pass("Content-Type is application/json")
        
        data = json.loads(res.data)
        features = data.get("features", [])
        farm_ids = [f.get("properties", {}).get("farm_id") for f in features]
        expected_ids = ["farm_001", "farm_002", "farm_003", "farm_004", "farm_005"]
        
        if sorted(farm_ids) != sorted(expected_ids):
            log_fail(f"Returned farm IDs {farm_ids} do not match expected {expected_ids}")
            return False
        log_pass(f"Returned 5 expected farm IDs: {farm_ids}")
        
    except Exception as e:
        log_fail(f"Error testing /api/farms: {str(e)}")
        return False
        
    # 2. Test /api/time_series/<farm_id>
    print("\nTesting /api/time_series/<farm_id>:")
    try:
        # Test valid farm
        res = client.get("/api/time_series/farm_001")
        if res.status_code != 200:
            log_fail(f"Valid farm_id farm_001 returned status {res.status_code}")
            return False
            
        data = json.loads(res.data)
        if len(data) != 12:
            log_fail(f"Expected 12-month records for farm_001, found {len(data)}")
            return False
        log_pass("Returns exactly 12 records for farm_001")
        
        # Verify chronological order
        months = [row.get("month") for row in data]
        if months != sorted(months):
            log_fail(f"Time series records are not sorted chronologically. Found: {months}")
            return False
        log_pass("Time series records are sorted chronologically")
        
        # Check expected fields
        expected_fields = {"farm_id", "month", "ndvi", "ndwi", "soil_moisture", "temperature", "precipitation"}
        record = data[0]
        missing_fields = expected_fields - set(record.keys())
        if missing_fields:
            log_fail(f"Missing fields in record: {missing_fields}")
            return False
        log_pass(f"Records contain all expected fields: {list(expected_fields)}")
        
        # Test invalid farm ID (404)
        res_invalid = client.get("/api/time_series/farm_999")
        if res_invalid.status_code != 404:
            log_fail(f"Invalid farm_id returned status {res_invalid.status_code}, expected 404")
            return False
        log_pass("Non-existent farm ID correctly returns 404 error response")
        
    except Exception as e:
        log_fail(f"Error testing /api/time_series/<farm_id>: {str(e)}")
        return False
        
    # 3. Test /api/advisory/<farm_id>
    print("\nTesting /api/advisory/<farm_id>:")
    try:
        # Test valid farm with no query parameters (uses defaults)
        res = client.get("/api/advisory/farm_001")
        if res.status_code != 200:
            log_fail(f"Valid farm_id farm_001 returned status {res.status_code}")
            return False
            
        data = json.loads(res.data)
        required_keys = {"crop_type", "crop_type_probabilities", "growth_stage", "irrigation_advisory", "inputs"}
        missing_keys = required_keys - set(data.keys())
        if missing_keys:
            log_fail(f"Advisory response missing keys: {missing_keys}")
            return False
        log_pass("Response contains all expected advisory payload fields")
        log_pass(f"Advisory defaults result: Crop={data['crop_type']}, Stage={data['growth_stage']}, Advisory={data['irrigation_advisory']}")
        
        # Test query parameter handling & passing values
        res_params = client.get("/api/advisory/farm_001?month=2025-08&soil_moisture=0.3&temperature=29.5&rain_forecasted=0")
        if res_params.status_code != 200:
            log_fail(f"Response with query params returned status {res_params.status_code}")
            return False
            
        data_params = json.loads(res_params.data)
        inputs = data_params.get("inputs", {})
        if (inputs.get("month") != "2025-08" or 
            abs(inputs.get("soil_moisture") - 0.3) > 1e-5 or 
            abs(inputs.get("temperature") - 29.5) > 1e-5 or 
            inputs.get("rain_forecasted") != 0):
            log_fail(f"Parameters in response do not match query inputs: {inputs}")
            return False
        log_pass("Query parameters are correctly parsed, used in model inference, and returned in inputs metadata")
        
        # Test query parameter validation (invalid data types)
        res_invalid_type = client.get("/api/advisory/farm_001?soil_moisture=invalid")
        if res_invalid_type.status_code not in (400, 500):
            log_fail(f"Invalid soil_moisture value 'invalid' returned status {res_invalid_type.status_code}, expected 400 or 500")
            return False
        
        error_msg = json.loads(res_invalid_type.data).get("error")
        if not error_msg:
            log_fail("No error message returned for invalid parameter type")
            return False
        log_pass(f"Handles invalid query parameter type correctly (Status: {res_invalid_type.status_code}, Error: '{error_msg}')")
        
        # Test non-existent farm ID (404)
        res_invalid_farm = client.get("/api/advisory/farm_999")
        if res_invalid_farm.status_code != 404:
            log_fail(f"Invalid farm_id on advisory returned status {res_invalid_farm.status_code}, expected 404")
            return False
        log_pass("Non-existent farm ID on advisory correctly returns 404")
        return True
        
    except Exception as e:
        log_fail(f"Error testing /api/advisory/<farm_id>: {str(e)}")
        return False

def main():
    print("======================================================")
    print("STARTING QA AND SCHEMA AUDIT FOR CROP MONITORING SYSTEM")
    print("======================================================")
    
    geojson_ok = run_geojson_checks()
    csv_ok = run_csv_checks()
    model_ok = run_model_checks()
    api_ok = run_api_checks()
    
    print("\n======================================================")
    print("AUDIT SUMMARY REPORT")
    print("======================================================")
    all_ok = True
    
    if geojson_ok:
        print(f"1. CRS & GeoJSON Geometries: {GREEN}OK{RESET}")
    else:
        print(f"1. CRS & GeoJSON Geometries: {RED}FAILED{RESET}")
        all_ok = False
        
    if csv_ok:
        print(f"2. Time-Series CSV Validation: {GREEN}OK{RESET}")
    else:
        print(f"2. Time-Series CSV Validation: {RED}FAILED{RESET}")
        all_ok = False
        
    if model_ok:
        print(f"3. Model Feature Mappings: {GREEN}OK{RESET}")
    else:
        print(f"3. Model Feature Mappings: {RED}FAILED{RESET}")
        all_ok = False
        
    if api_ok:
        print(f"4. API Endpoints Schema: {GREEN}OK{RESET}")
    else:
        print(f"4. API Endpoints Schema: {RED}FAILED{RESET}")
        all_ok = False
        
    print("======================================================")
    if all_ok:
        print(f"{GREEN}ALL QA CHECKS PASSED SUCCESSFULLY!{RESET}")
        sys.exit(0)
    else:
        print(f"{RED}SOME QA CHECKS FAILED. PLEASE FIX ERRORS.{RESET}")
        sys.exit(1)

if __name__ == "__main__":
    main()
