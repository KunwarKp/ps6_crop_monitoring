import os
import sys
import traceback

# Dynamically set up path to import from backend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from backend.inference import predict_crop_and_irrigation

# Define profiles for crops (12 months from July to June)
# Profiles based on train_ml_models.py base profiles
ndvi_soybean = [0.15, 0.40, 0.70, 0.70, 0.40, 0.15, 0.15, 0.15, 0.15, 0.15, 0.15, 0.15]
ndwi_soybean = [-0.10, 0.10, 0.35, 0.35, 0.05, -0.15, -0.15, -0.15, -0.15, -0.15, -0.15, -0.15]

ndvi_cotton = [0.15, 0.33, 0.51, 0.75, 0.75, 0.75, 0.35, 0.15, 0.15, 0.15, 0.15, 0.15]
ndwi_cotton = [-0.10, 0.05, 0.20, 0.40, 0.40, 0.40, 0.00, -0.15, -0.15, -0.15, -0.15, -0.15]


def run_tests():
    print("=" * 80)
    print("STARTING CROP MONITORING & IRRIGATION ADVISORY SCENARIO TESTS")
    print("=" * 80)

    results = []

    # ----------------------------------------------------
    # SCENARIO A: Severe Drought (Soybean in July/August)
    # ----------------------------------------------------
    print("\nRunning Scenario A: Severe Drought...")
    try:
        # Soybean in July, low soil moisture, high temp, no rain, low NDWI
        ndvi_history = ndvi_soybean.copy()
        ndwi_history = ndwi_soybean.copy()
        # Ensure July (index 0) has low NDWI (-0.15)
        ndwi_history[0] = -0.15
        
        res = predict_crop_and_irrigation(
            ndvi_history=ndvi_history,
            ndwi_history=ndwi_history,
            current_month="July",
            soil_moisture=0.20,
            temperature=38.0,
            rain_forecasted=0
        )
        
        assert res["crop_type"] == "Soybean", f"Expected Soybean, got {res['crop_type']}"
        assert res["growth_stage"] == "Growth", f"Expected Growth stage, got {res['growth_stage']}"
        assert res["irrigation_advisory"] == "Irrigate Now", f"Expected 'Irrigate Now', got '{res['irrigation_advisory']}'"
        
        results.append({
            "scenario": "Scenario A: Severe Drought (Soybean July)",
            "status": "PASS",
            "details": f"Crop: {res['crop_type']}, Stage: {res['growth_stage']}, Advisory: {res['irrigation_advisory']}"
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario A: Severe Drought (Soybean July)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    # ----------------------------------------------------
    # SCENARIO B: Heavy Rainfall / Flood
    # ----------------------------------------------------
    print("\nRunning Scenario B1: Rain Forecasted, Low Moisture...")
    try:
        res = predict_crop_and_irrigation(
            ndvi_history=ndvi_soybean,
            ndwi_history=ndwi_soybean,
            current_month="July",
            soil_moisture=0.20,
            temperature=26.0,
            rain_forecasted=1
        )
        
        assert res["crop_type"] == "Soybean", f"Expected Soybean, got {res['crop_type']}"
        assert res["growth_stage"] == "Growth", f"Expected Growth, got {res['growth_stage']}"
        assert res["irrigation_advisory"] == "Postpone Irrigation", f"Expected 'Postpone Irrigation', got '{res['irrigation_advisory']}'"
        
        results.append({
            "scenario": "Scenario B1: Rain Forecasted, Low Moisture (Soybean July)",
            "status": "PASS",
            "details": f"Crop: {res['crop_type']}, Stage: {res['growth_stage']}, Advisory: {res['irrigation_advisory']}"
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario B1: Rain Forecasted, Low Moisture (Soybean July)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    print("\nRunning Scenario B2: High Soil Moisture (Flood)...")
    try:
        # High soil moisture (0.85), rain or no rain forecasted
        res = predict_crop_and_irrigation(
            ndvi_history=ndvi_soybean,
            ndwi_history=ndwi_soybean,
            current_month="July",
            soil_moisture=0.85,
            temperature=26.0,
            rain_forecasted=0
        )
        
        assert res["crop_type"] == "Soybean", f"Expected Soybean, got {res['crop_type']}"
        assert res["growth_stage"] == "Growth", f"Expected Growth, got {res['growth_stage']}"
        assert res["irrigation_advisory"] == "No Action Needed", f"Expected 'No Action Needed', got '{res['irrigation_advisory']}'"
        
        results.append({
            "scenario": "Scenario B2: High Soil Moisture / Flood (Soybean July)",
            "status": "PASS",
            "details": f"Crop: {res['crop_type']}, Stage: {res['growth_stage']}, Advisory: {res['irrigation_advisory']}"
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario B2: High Soil Moisture / Flood (Soybean July)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    # ----------------------------------------------------
    # SCENARIO C: Growth Stage Transitions
    # ----------------------------------------------------
    print("\nRunning Scenario C1: Cotton during Peak Growth (October)...")
    try:
        # Cotton in peak growth, low moisture, dry/warm conditions
        res = predict_crop_and_irrigation(
            ndvi_history=ndvi_cotton,
            ndwi_history=ndwi_cotton,
            current_month="October",
            soil_moisture=0.20,
            temperature=30.0,
            rain_forecasted=0
        )
        
        assert res["crop_type"] == "Cotton", f"Expected Cotton, got {res['crop_type']}"
        assert res["growth_stage"] == "Peak", f"Expected Peak, got {res['growth_stage']}"
        assert res["irrigation_advisory"] == "Irrigate Now", f"Expected 'Irrigate Now', got '{res['irrigation_advisory']}'"
        
        results.append({
            "scenario": "Scenario C1: Cotton Peak Growth (October)",
            "status": "PASS",
            "details": f"Crop: {res['crop_type']}, Stage: {res['growth_stage']}, Advisory: {res['irrigation_advisory']}"
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario C1: Cotton Peak Growth (October)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    print("\nRunning Scenario C2: Cotton during Harvest/Fallow (January)...")
    try:
        # Cotton in harvest/fallow, low moisture, dry/warm conditions
        res = predict_crop_and_irrigation(
            ndvi_history=ndvi_cotton,
            ndwi_history=ndwi_cotton,
            current_month="January",
            soil_moisture=0.20,
            temperature=30.0,
            rain_forecasted=0
        )
        
        assert res["crop_type"] == "Cotton", f"Expected Cotton, got {res['crop_type']}"
        assert res["growth_stage"] == "Harvest", f"Expected Harvest, got {res['growth_stage']}"
        assert res["irrigation_advisory"] == "No Action Needed", f"Expected 'No Action Needed', got '{res['irrigation_advisory']}'"
        
        results.append({
            "scenario": "Scenario C2: Cotton Harvest/Fallow (January)",
            "status": "PASS",
            "details": f"Crop: {res['crop_type']}, Stage: {res['growth_stage']}, Advisory: {res['irrigation_advisory']}"
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario C2: Cotton Harvest/Fallow (January)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    # ----------------------------------------------------
    # SCENARIO D: Fallback Logic
    # ----------------------------------------------------
    print("\nRunning Scenario D1: Missing/Short NDVI history...")
    try:
        # Length of history is 11 (invalid)
        invalid_ndvi = ndvi_soybean[:-1]
        try:
            predict_crop_and_irrigation(
                ndvi_history=invalid_ndvi,
                ndwi_history=ndwi_soybean,
                current_month="July",
                soil_moisture=0.45,
                temperature=30.0,
                rain_forecasted=0
            )
            raised = False
        except ValueError as ve:
            raised = True
            assert "must both contain exactly 12 monthly values" in str(ve), f"Unexpected error message: {ve}"
            
        assert raised, "Expected ValueError for short history, but no error was raised."
        
        results.append({
            "scenario": "Scenario D1: Missing/Short History (ValueError raised)",
            "status": "PASS",
            "details": "Correctly raised ValueError for history length of 11."
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario D1: Missing/Short History (ValueError raised)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    print("\nRunning Scenario D2: Invalid/None month index fallback...")
    try:
        # Invalid month string - should default to index 0 (July)
        res_invalid = predict_crop_and_irrigation(
            ndvi_history=ndvi_soybean,
            ndwi_history=ndvi_soybean,
            current_month="InvalidMonth",
            soil_moisture=0.20,
            temperature=38.0,
            rain_forecasted=0
        )
        assert res_invalid["growth_stage"] == "Growth", f"Expected Growth (from July default), got {res_invalid['growth_stage']}"
        
        # None current month - should default to index 0 (July)
        res_none = predict_crop_and_irrigation(
            ndvi_history=ndvi_soybean,
            ndwi_history=ndvi_soybean,
            current_month=None,
            soil_moisture=0.20,
            temperature=38.0,
            rain_forecasted=0
        )
        assert res_none["growth_stage"] == "Growth", f"Expected Growth (from July default), got {res_none['growth_stage']}"
        
        # Large month index (e.g. 15) - should parse via modulo 12 (index 3, October, Peak)
        res_modulo = predict_crop_and_irrigation(
            ndvi_history=ndvi_soybean,
            ndwi_history=ndvi_soybean,
            current_month=15,
            soil_moisture=0.20,
            temperature=38.0,
            rain_forecasted=0
        )
        assert res_modulo["growth_stage"] == "Peak", f"Expected Peak (index 3), got {res_modulo['growth_stage']}"

        results.append({
            "scenario": "Scenario D2: Month Fallback Logic (Invalid/None/Modulo)",
            "status": "PASS",
            "details": "Correctly defaulted invalid/None to index 0 (July) and wrapped index 15 to index 3 (October)."
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario D2: Month Fallback Logic (Invalid/None/Modulo)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    print("\nRunning Scenario D3: Out-of-range simulation inputs...")
    try:
        # Negative soil moisture (-0.5) and high temperature (99.0)
        res_out_bounds = predict_crop_and_irrigation(
            ndvi_history=ndvi_soybean,
            ndwi_history=ndvi_soybean,
            current_month="July",
            soil_moisture=-0.5,
            temperature=99.0,
            rain_forecasted=0
        )
        # Decision tree should split on thresholds and still produce a valid class
        assert res_out_bounds["irrigation_advisory"] in ["Irrigate Now", "No Action Needed", "Postpone Irrigation"]
        
        results.append({
            "scenario": "Scenario D3: Out-of-range inputs (negative moisture / extreme temp)",
            "status": "PASS",
            "details": f"Successfully predicted without crashing. Advisory: {res_out_bounds['irrigation_advisory']}"
        })
    except Exception as e:
        results.append({
            "scenario": "Scenario D3: Out-of-range inputs (negative moisture / extreme temp)",
            "status": "FAIL",
            "details": f"Error: {str(e)}"
        })
        traceback.print_exc()

    # ----------------------------------------------------
    # PRINT STRUCTURED REPORT
    # ----------------------------------------------------
    print("\n" + "=" * 80)
    print("                              ENVIRONMENTAL SCENARIO TEST REPORT")
    print("=" * 80)
    print(f"{'Scenario / Test Case':<55} | {'Status':<6} | {'Details / Outcome'}")
    print("-" * 80)
    
    all_passed = True
    for res in results:
        print(f"{res['scenario']:<55} | {res['status']:<6} | {res['details']}")
        if res['status'] == "FAIL":
            all_passed = False
            
    print("=" * 80)
    if all_passed:
        print("RESULT: ALL SCENARIO TESTS PASSED SUCCESSFULLY!")
        print("=" * 80)
        sys.exit(0)
    else:
        print("RESULT: SOME SCENARIO TESTS FAILED. PLEASE CHECK THE DETAILS ABOVE.")
        print("=" * 80)
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
