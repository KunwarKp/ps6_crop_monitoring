import os
import joblib
import numpy as np

# Resolve models path dynamically based on this file's location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

crop_model_path = os.path.join(MODELS_DIR, "crop_classifier.joblib")
crop_encoder_path = os.path.join(MODELS_DIR, "crop_label_encoder.joblib")
irr_model_path = os.path.join(MODELS_DIR, "irrigation_classifier.joblib")
irr_stage_encoder_path = os.path.join(MODELS_DIR, "irrigation_stage_encoder.joblib")
irr_advisory_encoder_path = os.path.join(MODELS_DIR, "irrigation_advisory_encoder.joblib")

# Global variables to cache the loaded models
_CROP_MODEL = None
_CROP_ENCODER = None
_IRR_MODEL = None
_IRR_STAGE_ENCODER = None
_IRR_ADVISORY_ENCODER = None

def load_models():
    """
    Loads models and encoders into memory if not already cached.
    """
    global _CROP_MODEL, _CROP_ENCODER, _IRR_MODEL, _IRR_STAGE_ENCODER, _IRR_ADVISORY_ENCODER
    if _CROP_MODEL is None:
        if not os.path.exists(crop_model_path):
            raise FileNotFoundError(f"Trained models not found at {MODELS_DIR}. Please run the training script first.")
        
        _CROP_MODEL = joblib.load(crop_model_path)
        _CROP_ENCODER = joblib.load(crop_encoder_path)
        _IRR_MODEL = joblib.load(irr_model_path)
        _IRR_STAGE_ENCODER = joblib.load(irr_stage_encoder_path)
        _IRR_ADVISORY_ENCODER = joblib.load(irr_advisory_encoder_path)

def get_growth_stage(crop, month_idx):
    """
    Derives growth stage based on crop type and month index.
    Months are indexed 0 to 11 (0=July, 11=June).
    """
    if crop == "Soybean":
        if month_idx <= 1: return "Growth"
        elif month_idx <= 3: return "Peak"
        elif month_idx == 4: return "Harvest"
        else: return "Fallow"
    elif crop == "Cotton":
        if month_idx <= 2: return "Growth"
        elif month_idx <= 5: return "Peak"
        elif month_idx == 6: return "Harvest"
        else: return "Fallow"
    elif crop == "Sugarcane":
        if month_idx <= 3: return "Growth"
        elif month_idx <= 8: return "Peak"
        else: return "Fallow"
    elif crop == "Pigeonpea (Tur)":
        if month_idx <= 3: return "Growth"
        elif month_idx <= 6: return "Peak"
        elif month_idx == 7: return "Harvest"
        else: return "Fallow"
    elif crop == "Maize":
        if month_idx <= 1: return "Growth"
        elif month_idx == 2: return "Peak"
        elif month_idx == 3: return "Harvest"
        else: return "Fallow"
    return "Fallow"

# Extraterrestrial solar radiation Ra (in mm/day) for 20 degrees North latitude (Maharashtra, India)
RA_LOOKUP = {
    0: 16.5,  # July
    1: 16.2,  # August
    2: 15.3,  # September
    3: 13.7,  # October
    4: 11.9,  # November
    5: 10.9,  # December
    6: 11.2,  # January
    7: 12.8,  # February
    8: 14.7,  # March
    9: 16.1,  # April
    10: 16.7, # May
    11: 16.8  # June
}

# Empirical temperature range (Tmax - Tmin in °C) for Aurangabad, Maharashtra
TRANGE_LOOKUP = {
    0: 6.5,   # July (Monsoon)
    1: 6.0,   # August (Monsoon)
    2: 7.5,   # September (Monsoon)
    3: 12.0,  # October (Winter start)
    4: 13.5,  # November (Winter)
    5: 14.0,  # December (Winter)
    6: 14.5,  # January (Winter)
    7: 15.0,  # February (Summer start)
    8: 15.5,  # March (Summer)
    9: 16.0,  # April (Summer)
    10: 15.5, # May (Summer)
    11: 10.0  # June (Monsoon start)
}

def get_crop_coefficient(crop, growth_stage):
    """
    FAO-56 Crop Coefficients (Kc) based on crop type and growth stage.
    """
    if crop == "Soybean":
        if growth_stage == "Growth": return 0.30
        elif growth_stage == "Peak": return 1.15
        elif growth_stage == "Harvest": return 0.50
        else: return 0.10  # Fallow
    elif crop == "Cotton":
        if growth_stage == "Growth": return 0.35
        elif growth_stage == "Peak": return 1.20
        elif growth_stage == "Harvest": return 0.60
        else: return 0.10
    elif crop == "Sugarcane":
        if growth_stage == "Growth": return 0.40
        elif growth_stage == "Peak": return 1.25
        elif growth_stage == "Harvest": return 0.70
        else: return 0.10
    elif crop == "Pigeonpea (Tur)":
        if growth_stage == "Growth": return 0.30
        elif growth_stage == "Peak": return 1.10
        elif growth_stage == "Harvest": return 0.50
        else: return 0.10
    elif crop == "Maize":
        if growth_stage == "Growth": return 0.30
        elif growth_stage == "Peak": return 1.20
        elif growth_stage == "Harvest": return 0.60
        else: return 0.10
    return 0.10

def predict_crop_and_irrigation(ndvi_history, ndwi_history, current_month, soil_moisture, temperature, rain_forecasted, precipitation=None, soil_moisture_history=None):
    """
    Predicts crop type and recommends irrigation advisory for a farm.
    Incorporates an FAO-56 Crop Water Balance model evaluating evapotranspiration and deficit.
    """
    # Make sure models are loaded
    load_models()
    
    # 1. Prepare Crop Type Classification Features (12 NDVI + 12 NDWI = 24 features)
    if len(ndvi_history) != 12 or len(ndwi_history) != 12:
        raise ValueError("ndvi_history and ndwi_history must both contain exactly 12 monthly values.")
        
    crop_features = np.array(ndvi_history + ndwi_history).reshape(1, -1)
    
    # Predict Crop Class
    crop_class_encoded = _CROP_MODEL.predict(crop_features)[0]
    crop_type = _CROP_ENCODER.inverse_transform([crop_class_encoded])[0]
    
    # Predict Crop Class Probabilities
    crop_probs = _CROP_MODEL.predict_proba(crop_features)[0]
    crop_prob_dict = {
        _CROP_ENCODER.inverse_transform([i])[0]: float(prob) 
        for i, prob in enumerate(crop_probs)
    }
    
    # 2. Determine Month Index
    months_list = ["2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
                   "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
    month_names = ["july", "august", "september", "october", "november", "december", 
                   "january", "february", "march", "april", "may", "june"]
    
    if isinstance(current_month, int):
        month_idx = current_month % 12
    elif isinstance(current_month, str):
        current_month_lower = current_month.lower()
        if current_month in months_list:
            month_idx = months_list.index(current_month)
        elif current_month_lower in month_names:
            month_idx = month_names.index(current_month_lower)
        else:
            try:
                month_val = int(current_month.split("-")[-1])
                month_idx = (month_val - 7) % 12
            except ValueError:
                month_idx = 0
    else:
        month_idx = 0
        
    # Derive Growth Stage based on crop type and month
    growth_stage = get_growth_stage(crop_type, month_idx)
    
    # 3. FAO-56 Crop Water Balance Computations
    # A. Hargreaves Reference Evapotranspiration (ET0, mm/day)
    ra = RA_LOOKUP.get(month_idx, 15.0)
    t_range = TRANGE_LOOKUP.get(month_idx, 10.0)
    et0 = 0.0023 * ra * (temperature + 17.8) * (t_range ** 0.5)
    
    # B. Crop Coefficient (Kc) and Crop Evapotranspiration (ETc, mm/day)
    kc = get_crop_coefficient(crop_type, growth_stage)
    etc = kc * et0
    
    # C. 8-Day Crop Water Demand (mm)
    etc_8day = etc * 8.0
    
    # D. Effective 8-Day Precipitation Contribution (mm)
    # Approximate 8-day rainfall fraction of monthly total
    monthly_precip = precipitation if precipitation is not None else 0.0
    rain_8day = (monthly_precip / 30.0) * 8.0
    effective_rain = rain_8day * 0.70  # SCS-CN fraction estimate
    
    # E. Soil Moisture Available Contribution (mm)
    sm_cont = soil_moisture * 50.0
    
    # F. 8-Day Net Water Deficit (mm)
    if growth_stage in ["Fallow", "Harvest"]:
        water_deficit = 0.0
    else:
        water_deficit = max(0.0, etc_8day - (effective_rain + sm_cont))
        
    # 3.1 Moisture Stress Detection Indices (VCI & SMI)
    ndvi_min = min(ndvi_history)
    ndvi_max = max(ndvi_history)
    current_ndvi = ndvi_history[month_idx]
    if ndvi_max > ndvi_min:
        vci = 100.0 * (current_ndvi - ndvi_min) / (ndvi_max - ndvi_min)
    else:
        vci = 50.0
    vci = max(0.0, min(100.0, vci))
    
    if soil_moisture_history is not None and len(soil_moisture_history) > 0:
        sm_min = min(soil_moisture_history)
        sm_max = max(soil_moisture_history)
    else:
        sm_min, sm_max = 0.1, 0.9
        
    if sm_max > sm_min:
        smi = 100.0 * (soil_moisture - sm_min) / (sm_max - sm_min)
    else:
        smi = 50.0
    smi = max(0.0, min(100.0, smi))
    
    # Stage-wise moisture stress status
    if growth_stage in ["Fallow", "Harvest"]:
        stress_status = "No Stress (Inactive)"
    else:
        if smi < 35.0 or vci < 40.0:
            stress_status = "Severe Stress"
        elif smi < 55.0 or vci < 60.0:
            stress_status = "Moderate Stress"
        else:
            stress_status = "Optimal (No Stress)"
    
    # 4. Predict Irrigation Recommendation
    # Features for irrigation: crop_type_encoded, growth_stage_encoded, ndvi, ndwi, soil_moisture, temperature, rain_forecasted
    crop_encoded_val = _CROP_ENCODER.transform([crop_type])[0]
    
    if growth_stage in _IRR_STAGE_ENCODER.classes_:
        stage_encoded_val = _IRR_STAGE_ENCODER.transform([growth_stage])[0]
    else:
        stage_encoded_val = _IRR_STAGE_ENCODER.transform([_IRR_STAGE_ENCODER.classes_[0]])[0]
        
    current_ndvi = ndvi_history[month_idx]
    current_ndwi = ndwi_history[month_idx]
    
    irrigation_features = np.array([[
        crop_encoded_val,
        stage_encoded_val,
        current_ndvi,
        current_ndwi,
        soil_moisture,
        temperature,
        rain_forecasted
    ]])
    
    # Run ML Model to get base advisory classification
    irr_class_encoded = _IRR_MODEL.predict(irrigation_features)[0]
    advisory = _IRR_ADVISORY_ENCODER.inverse_transform([irr_class_encoded])[0]
    
    # Override/Augment advisory with physical water deficit thresholds
    if growth_stage not in ["Fallow", "Harvest"]:
        if water_deficit > 12.0 or advisory in ["Irrigate Now", "Postpone Irrigation"]:
            if rain_forecasted == 1:
                advisory = "Postpone Irrigation"
            else:
                advisory = "Irrigate Now"
        else:
            advisory = "No Action Needed"
            
    return {
        "crop_type": crop_type,
        "crop_type_probabilities": crop_prob_dict,
        "growth_stage": growth_stage,
        "irrigation_advisory": advisory,
        "water_balance": {
            "et0_daily": round(et0, 2),
            "kc": round(kc, 2),
            "etc_daily": round(etc, 2),
            "etc_8day": round(etc_8day, 1),
            "effective_rain_8day": round(effective_rain, 1),
            "soil_moisture_contribution": round(sm_cont, 1),
            "water_deficit_8day": round(water_deficit, 1)
        },
        "moisture_stress": {
            "vci": round(vci, 1),
            "smi": round(smi, 1),
            "stress_status": stress_status
        }
    }
