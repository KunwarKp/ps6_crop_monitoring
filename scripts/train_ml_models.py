import os
import json
import random
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
import joblib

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

def get_base_profile(crop, i):
    """
    Generates a base monthly profile with random variation for a crop and month index.
    i: 0=July, 1=August, ..., 11=June.
    """
    # Model climate and soil moisture base ranges for Maharashtra, India
    if i in [0, 1]:  # Jul-Aug (Monsoon Peak)
        precip = random.uniform(180.0, 300.0)
        temp = random.uniform(24.0, 28.0)
        soil_moist = random.uniform(0.7, 0.9)
    elif i in [2, 3]:  # Sep-Oct (Post-Monsoon)
        precip = random.uniform(80.0, 180.0)
        temp = random.uniform(26.0, 30.0)
        soil_moist = random.uniform(0.5, 0.8)
    elif i in [4, 5, 6]:  # Nov-Jan (Winter / Rabi)
        precip = random.uniform(5.0, 30.0)
        temp = random.uniform(20.0, 25.0)
        soil_moist = random.uniform(0.3, 0.6)
    elif i in [7, 8]:  # Feb-Mar (Summer Start)
        precip = random.uniform(0.0, 10.0)
        temp = random.uniform(28.0, 34.0)
        soil_moist = random.uniform(0.2, 0.4)
    else:  # Apr, May, Jun (Peak Summer)
        if i == 11:  # June (Monsoon arrival)
            precip = random.uniform(50.0, 150.0)
            temp = random.uniform(30.0, 35.0)
            soil_moist = random.uniform(0.3, 0.6)
        else:
            precip = random.uniform(0.0, 5.0)
            temp = random.uniform(35.0, 40.0)
            soil_moist = random.uniform(0.1, 0.3)

    # Base NDVI and NDWI profiles
    if crop == "Soybean":
        if i <= 1:
            ndvi = 0.15 + i * 0.25
            ndwi = -0.1 + i * 0.2
        elif i <= 3:
            ndvi = 0.70
            ndwi = 0.35
        elif i == 4:
            ndvi = 0.40
            ndwi = 0.05
        else:
            ndvi = 0.15
            ndwi = -0.15
    elif crop == "Cotton":
        if i <= 2:
            ndvi = 0.15 + i * 0.18
            ndwi = -0.1 + i * 0.15
        elif i <= 5:
            ndvi = 0.75
            ndwi = 0.4
        elif i == 6:
            ndvi = 0.35
            ndwi = 0.0
        else:
            ndvi = 0.15
            ndwi = -0.15
    elif crop == "Sugarcane":
        if i <= 3:
            ndvi = 0.3 + i * 0.1
            ndwi = 0.1 + i * 0.08
        elif i <= 8:
            ndvi = 0.75
            ndwi = 0.4
        else:
            ndvi = 0.4
            ndwi = 0.1
    elif crop == "Pigeonpea (Tur)":
        if i <= 3:
            ndvi = 0.15 + i * 0.15
            ndwi = -0.1 + i * 0.12
        elif i <= 6:
            ndvi = 0.70
            ndwi = 0.35
        elif i == 7:
            ndvi = 0.30
            ndwi = -0.05
        else:
            ndvi = 0.15
            ndwi = -0.15
    else:  # Maize
        if i <= 1:
            ndvi = 0.20 + i * 0.25
            ndwi = -0.05 + i * 0.20
        elif i <= 2:
            ndvi = 0.78
            ndwi = 0.45
        elif i == 3:
            ndvi = 0.30
            ndwi = -0.05
        else:
            ndvi = 0.15
            ndwi = -0.15

    # Add random noise
    ndvi += random.uniform(-0.08, 0.08)
    ndwi += random.uniform(-0.08, 0.08)
    soil_moist += random.uniform(-0.08, 0.08)
    temp += random.uniform(-1.5, 1.5)
    precip += random.uniform(-15.0, 15.0)

    # Clip values to valid ranges
    ndvi = max(0.1, min(0.85, round(ndvi, 3)))
    ndwi = max(-0.2, min(0.5, round(ndwi, 3)))
    soil_moist = max(0.1, min(0.9, round(soil_moist, 3)))
    temp = max(20.0, min(40.0, round(temp, 1)))
    precip = max(0.0, min(300.0, round(precip, 1)))

    return ndvi, ndwi, soil_moist, temp, precip

def generate_augmented_dataset(num_farms=300):
    """
    Generates a balanced dataset of num_farms with 12 months profile each.
    """
    crops = ["Soybean", "Cotton", "Sugarcane", "Pigeonpea (Tur)", "Maize"]
    crop_X = []
    crop_y = []
    irrigation_rows = []
    time_series_rows = []

    for farm_idx in range(num_farms):
        farm_id = f"aug_farm_{farm_idx+1:03d}"
        crop = crops[farm_idx % len(crops)]
        
        ndvi_profile = []
        ndwi_profile = []
        
        for i in range(12):
            ndvi, ndwi, soil_moist, temp, precip = get_base_profile(crop, i)
            
            # Synthesize EVI and SAR ratio
            evi = ndvi * 0.85 + random.uniform(-0.04, 0.04)
            evi = max(0.05, min(0.8, round(evi, 3)))
            
            vv = -12.0 + soil_moist * 6.0 + random.uniform(-0.8, 0.8)
            vh = -20.0 + soil_moist * 5.0 + random.uniform(-1.0, 1.0)
            sar_ratio = round(vh - vv, 2)
            
            ndvi_profile.append(ndvi)
            ndwi_profile.append(ndwi)
            
            # Predict rain forecast probability based on precipitation
            if precip > 40.0:
                rain_forecasted = 1 if random.random() < 0.85 else 0
            else:
                rain_forecasted = 1 if random.random() < 0.10 else 0
                
            stage = get_growth_stage(crop, i)
            
            # Agronomic rules for irrigation recommendation
            if stage in ["Fallow", "Harvest"]:
                advisory = "No Action Needed"
            else:
                if rain_forecasted == 1:
                    if soil_moist < 0.55 or ndwi < 0.15:
                        advisory = "Postpone Irrigation"
                    else:
                        advisory = "No Action Needed"
                else:  # rain_forecasted == 0
                    if (soil_moist < 0.35 or ndwi < 0.0) and temp > 28.0:
                        advisory = "Irrigate Now"
                    else:
                        advisory = "No Action Needed"
                        
            irrigation_rows.append({
                "crop_type": crop,
                "growth_stage": stage,
                "ndvi": ndvi,
                "ndwi": ndwi,
                "soil_moisture": soil_moist,
                "temperature": temp,
                "rain_forecasted": rain_forecasted,
                "irrigation_advisory": advisory
            })
            
            time_series_rows.append({
                "farm_id": farm_id,
                "crop_type": crop,
                "month_idx": i,
                "ndvi": ndvi,
                "ndwi": ndwi,
                "evi": evi,
                "sar_vv": round(vv, 2),
                "sar_vh": round(vh, 2),
                "sar_ratio": sar_ratio,
                "soil_moisture": soil_moist,
                "temperature": temp,
                "precipitation": precip,
                "rain_forecasted": rain_forecasted,
                "irrigation_advisory": advisory
            })
            
        # 24 features: 12 NDVI followed by 12 NDWI
        crop_X.append(ndvi_profile + ndwi_profile)
        crop_y.append(crop)
        
    return crop_X, crop_y, irrigation_rows, time_series_rows

def main():
    backend_data_dir = "c:/Users/singh/Downloads/ps6_crop_monitoring/backend/data"
    backend_models_dir = "c:/Users/singh/Downloads/ps6_crop_monitoring/backend/models"
    os.makedirs(backend_data_dir, exist_ok=True)
    os.makedirs(backend_models_dir, exist_ok=True)
    
    print("Synthesizing augmented dataset (300 farms)...")
    crop_X, crop_y, irrigation_rows, time_series_rows = generate_augmented_dataset(num_farms=300)
    
    # Save augmented time-series to CSV
    csv_path = os.path.join(backend_data_dir, "augmented_time_series.csv")
    df_ts = pd.DataFrame(time_series_rows)
    df_ts.to_csv(csv_path, index=False)
    print(f"Saved augmented dataset to {csv_path}")
    
    # ----------------------------------------------------
    # 1. Train Crop Type Classifier
    # ----------------------------------------------------
    print("\n--- Training Crop Type Classifier ---")
    crop_encoder = LabelEncoder()
    crop_y_encoded = crop_encoder.fit_transform(crop_y)
    
    X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
        crop_X, crop_y_encoded, test_size=0.2, random_state=42, stratify=crop_y_encoded
    )
    
    crop_clf = RandomForestClassifier(n_estimators=100, random_state=42)
    crop_clf.fit(X_train_c, y_train_c)
    
    y_pred_c = crop_clf.predict(X_test_c)
    acc_c = accuracy_score(y_test_c, y_pred_c)
    p_c, r_c, f_c, _ = precision_recall_fscore_support(y_test_c, y_pred_c, average="weighted")
    print(f"Crop Classifier Accuracy: {acc_c:.4f}, F1-score: {f_c:.4f}")
    
    # Class-wise metrics for crop classification
    p_classes_c, r_classes_c, f_classes_c, _ = precision_recall_fscore_support(y_test_c, y_pred_c, average=None)
    crop_classes = crop_encoder.classes_
    class_metrics_c = {}
    for idx, cls_name in enumerate(crop_classes):
        class_metrics_c[cls_name] = {
            "precision": float(p_classes_c[idx]),
            "recall": float(r_classes_c[idx]),
            "f1_score": float(f_classes_c[idx])
        }
        
    # ----------------------------------------------------
    # 2. Train Irrigation Advisory Classifier
    # ----------------------------------------------------
    print("\n--- Training Irrigation Advisory Classifier ---")
    
    # Augment data with randomized scenarios to cover extreme edge cases (like out-of-season drought)
    print("Augmenting advisory training data with randomized weather scenarios to prevent shortcut learning...")
    for _ in range(5000):
        crop = random.choice(["Soybean", "Cotton", "Sugarcane", "Pigeonpea (Tur)", "Maize"])
        stage = random.choice(["Fallow", "Growth", "Harvest", "Peak"])
        ndvi = random.uniform(0.1, 0.85)
        ndwi = random.uniform(-0.2, 0.5)
        soil_moist = random.uniform(0.1, 0.9)
        temp = random.uniform(20.0, 40.0)
        rain_forecasted = random.choice([0, 1])
        
        if stage in ["Fallow", "Harvest"]:
            advisory = "No Action Needed"
        else:
            if rain_forecasted == 1:
                if soil_moist < 0.55 or ndwi < 0.15:
                    advisory = "Postpone Irrigation"
                else:
                    advisory = "No Action Needed"
            else:  # rain_forecasted == 0
                if (soil_moist < 0.35 or ndwi < 0.0) and temp > 28.0:
                    advisory = "Irrigate Now"
                else:
                    advisory = "No Action Needed"
                    
        irrigation_rows.append({
            "crop_type": crop,
            "growth_stage": stage,
            "ndvi": ndvi,
            "ndwi": ndwi,
            "soil_moisture": soil_moist,
            "temperature": temp,
            "rain_forecasted": rain_forecasted,
            "irrigation_advisory": advisory
        })

    df_irr = pd.DataFrame(irrigation_rows)
    
    # Encode categorical features and target
    df_irr["crop_type_encoded"] = crop_encoder.transform(df_irr["crop_type"])
    
    stage_encoder = LabelEncoder()
    df_irr["growth_stage_encoded"] = stage_encoder.fit_transform(df_irr["growth_stage"])
    
    advisory_encoder = LabelEncoder()
    df_irr["irrigation_advisory_encoded"] = advisory_encoder.fit_transform(df_irr["irrigation_advisory"])
    
    features_irr = [
        "crop_type_encoded",
        "growth_stage_encoded",
        "ndvi",
        "ndwi",
        "soil_moisture",
        "temperature",
        "rain_forecasted"
    ]
    
    X_irr = df_irr[features_irr].values
    y_irr = df_irr["irrigation_advisory_encoded"].values
    
    X_train_i, X_test_i, y_train_i, y_test_i = train_test_split(
        X_irr, y_irr, test_size=0.2, random_state=42, stratify=y_irr
    )
    
    # Using DecisionTreeClassifier with max_depth=8 since rules are step-based and now cover extreme edge cases
    irr_clf = DecisionTreeClassifier(max_depth=8, random_state=42)
    irr_clf.fit(X_train_i, y_train_i)
    
    y_pred_i = irr_clf.predict(X_test_i)
    acc_i = accuracy_score(y_test_i, y_pred_i)
    p_i, r_i, f_i, _ = precision_recall_fscore_support(y_test_i, y_pred_i, average="weighted")
    print(f"Irrigation Advisory Classifier Accuracy: {acc_i:.4f}, F1-score: {f_i:.4f}")
    
    # Class-wise metrics for irrigation advisory classification
    p_classes_i, r_classes_i, f_classes_i, _ = precision_recall_fscore_support(y_test_i, y_pred_i, average=None)
    advisory_classes = advisory_encoder.classes_
    class_metrics_i = {}
    for idx, cls_name in enumerate(advisory_classes):
        class_metrics_i[cls_name] = {
            "precision": float(p_classes_i[idx]),
            "recall": float(r_classes_i[idx]),
            "f1_score": float(f_classes_i[idx])
        }

    # ----------------------------------------------------
    # 3. Save Metrics to JSON
    # ----------------------------------------------------
    metrics_report = {
        "crop_type_classifier": {
            "overall": {
                "accuracy": float(acc_c),
                "precision": float(p_c),
                "recall": float(r_c),
                "f1_score": float(f_c)
            },
            "class_wise": class_metrics_c
        },
        "irrigation_advisory_classifier": {
            "overall": {
                "accuracy": float(acc_i),
                "precision": float(p_i),
                "recall": float(r_i),
                "f1_score": float(f_i)
            },
            "class_wise": class_metrics_i
        }
    }
    
    metrics_path = os.path.join(backend_models_dir, "model_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics_report, f, indent=4)
    print(f"\nSaved model evaluation metrics to {metrics_path}")
    
    # ----------------------------------------------------
    # 4. Serialize Models and Preprocessors
    # ----------------------------------------------------
    crop_clf_path = os.path.join(backend_models_dir, "crop_classifier.joblib")
    crop_enc_path = os.path.join(backend_models_dir, "crop_label_encoder.joblib")
    irr_clf_path = os.path.join(backend_models_dir, "irrigation_classifier.joblib")
    irr_stage_enc_path = os.path.join(backend_models_dir, "irrigation_stage_encoder.joblib")
    irr_adv_enc_path = os.path.join(backend_models_dir, "irrigation_advisory_encoder.joblib")
    
    joblib.dump(crop_clf, crop_clf_path)
    joblib.dump(crop_encoder, crop_enc_path)
    joblib.dump(irr_clf, irr_clf_path)
    joblib.dump(stage_encoder, irr_stage_enc_path)
    joblib.dump(advisory_encoder, irr_adv_enc_path)
    
    print("Serialized all models and encoders to backend/models/")

if __name__ == "__main__":
    main()
