# Crop Monitoring & Irrigation Advisory Scenario Test Results

This report documents the verification of the irrigation recommendation system against diverse environmental and growth scenarios. Tests were conducted by simulating data directly through the ML model (`backend/inference.py`) and querying the Flask API endpoints.

## Test Executed On: 2026-06-17 01:58:46
**Working Directory:** `C:\Users\singh\Downloads\ps6_crop_monitoring`

---

## Scenario Testing Summary Table

| ID | Scenario | Farm | Month | Soil Moisture | Temp (°C) | Rain Forecast | Expected Advisory | Direct ML Advisory | Flask API Advisory | Status |
|----|----------|------|-------|---------------|-----------|---------------|-------------------|--------------------|--------------------|--------|
| 1 | Scenario 1: Peak Sugarcane Growth during Drought | farm_003 | 2025-11 | 0.15 | 38.0 | 0 | Irrigate Now | Irrigate Now | Irrigate Now | ✅ PASS |
| 2 | Scenario 2: Monsoon Heavy Rain | farm_002 | 2025-07 | 0.82 | 24.0 | 1 | No Action Needed or Postpone Irrigation | Postpone Irrigation | Postpone Irrigation | ✅ PASS |
| 3 | Scenario 3: Postponed Irrigation due to Forecasted Rain | farm_003 | 2025-11 | 0.38 | 24.0 | 1 | Postpone Irrigation | Postpone Irrigation | Postpone Irrigation | ✅ PASS |
| 4 | Scenario 4: Dry Fallow Field | farm_002 | 2026-02 | 0.12 | 32.0 | 0 | No Action Needed | No Action Needed | No Action Needed | ✅ PASS |

---

## Detailed Findings & Discrepancies Analysis

### Scenario 1: Scenario 1: Peak Sugarcane Growth during Drought
- **Description:** Sugarcane during its peak growth stage in November/December under severe drought conditions (soil moisture 0.15, temperature 38°C, and no rain forecasted). Crop water demand is high.
- **Inputs:** 
  - Farm ID: `farm_003`
  - Month: `2025-11`
  - Soil Moisture: `0.15`
  - Temperature: `38.0°C`
  - Rain Forecasted: `0`
- **Model Classification Details:**
  - Predicted Crop Type: `Sugarcane`
  - Growth Stage: `Peak`
- **Advisory Results:**
  - Expected: `Irrigate Now`
  - Direct ML Output: `Irrigate Now`
  - Flask API Output: `Irrigate Now`
- **Verification Status:** **`PASS`**

### Scenario 2: Scenario 2: Monsoon Heavy Rain
- **Description:** Soybean during its active growth stage in July/August with heavy rainfall. Soil is saturated (moisture 0.82), temperatures are moderate (24°C), and rain is forecasted.
- **Inputs:** 
  - Farm ID: `farm_002`
  - Month: `2025-07`
  - Soil Moisture: `0.82`
  - Temperature: `24.0°C`
  - Rain Forecasted: `1`
- **Model Classification Details:**
  - Predicted Crop Type: `Soybean`
  - Growth Stage: `Growth`
- **Advisory Results:**
  - Expected: `No Action Needed or Postpone Irrigation`
  - Direct ML Output: `Postpone Irrigation`
  - Flask API Output: `Postpone Irrigation`
- **Verification Status:** **`PASS`**

### Scenario 3: Scenario 3: Postponed Irrigation due to Forecasted Rain
- **Description:** Sugarcane in November with moderate soil dryness (moisture 0.38) and mild temperatures (24°C), but rain is forecasted. Irrigation should be postponed to conserve water.
- **Inputs:** 
  - Farm ID: `farm_003`
  - Month: `2025-11`
  - Soil Moisture: `0.38`
  - Temperature: `24.0°C`
  - Rain Forecasted: `1`
- **Model Classification Details:**
  - Predicted Crop Type: `Sugarcane`
  - Growth Stage: `Peak`
- **Advisory Results:**
  - Expected: `Postpone Irrigation`
  - Direct ML Output: `Postpone Irrigation`
  - Flask API Output: `Postpone Irrigation`
- **Verification Status:** **`PASS`**

### Scenario 4: Scenario 4: Dry Fallow Field
- **Description:** Soybean field in February. Since the soybean growth cycle finishes by November/December, the field is in a post-harvest fallow phase. No irrigation is needed despite very dry soil.
- **Inputs:** 
  - Farm ID: `farm_002`
  - Month: `2026-02`
  - Soil Moisture: `0.12`
  - Temperature: `32.0°C`
  - Rain Forecasted: `0`
- **Model Classification Details:**
  - Predicted Crop Type: `Soybean`
  - Growth Stage: `Fallow`
- **Advisory Results:**
  - Expected: `No Action Needed`
  - Direct ML Output: `No Action Needed`
  - Flask API Output: `No Action Needed`
- **Verification Status:** **`PASS`**

