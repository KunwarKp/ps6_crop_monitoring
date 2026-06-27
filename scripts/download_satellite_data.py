"""
Earth Engine Data Extractor for PS-6 Crop Monitoring & Irrigation Advisory
This script connects to Google Earth Engine to download and preprocess:
1. Sentinel-2 Optical Imagery (NDVI and NDWI calculation)
2. Sentinel-1 Microwave SAR Backscatter (for cloud-penetrating Kharif monitoring)
3. CHIRPS Monthly Precipitation (meteorological rainfall data)
4. NASA GLDAS/ERA5 Temperature (meteorological temperature grid data)

Extracts these parameters for the farm coordinates defined in farms.geojson.
"""

import os
import json
import pandas as pd
import ee

# Earth Engine Project Configuration
# In recent versions, Google Earth Engine requires a Google Cloud Project ID.
# Replace None with your GCP Project ID string (e.g., PROJECT_ID = 'my-gee-project')
PROJECT_ID = 'gen-lang-client-0166306328'

# 1. Initialize Google Earth Engine
try:
    print("Initializing Google Earth Engine...")
    if PROJECT_ID:
        ee.Initialize(project=PROJECT_ID)
    else:
        ee.Initialize()
except Exception as e:
    print("EE initialization failed. Please run 'earthengine authenticate' in your terminal first.")
    print("Error details: {}".format(e))
    exit(1)

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEOJSON_PATH = os.path.join(BASE_DIR, "backend", "data", "farms.geojson")
OUTPUT_CSV_PATH = os.path.join(BASE_DIR, "backend", "data", "real_satellite_time_series.csv")

if not os.path.exists(GEOJSON_PATH):
    print("Error: farms.geojson not found at {}".format(GEOJSON_PATH))
    exit(1)

# Load Farm Boundaries from GeoJSON
with open(GEOJSON_PATH, 'r') as f:
    geojson_data = json.load(f)

# Time period: July 2025 to June 2026
START_DATE = '2025-07-01'
END_DATE = '2026-06-30'

# List of months to process
months = [
    ("2025-07", '2025-07-01', '2025-07-31'),
    ("2025-08", '2025-08-01', '2025-08-31'),
    ("2025-09", '2025-09-01', '2025-09-30'),
    ("2025-10", '2025-10-01', '2025-10-31'),
    ("2025-11", '2025-11-01', '2025-11-30'),
    ("2025-12", '2025-12-01', '2025-12-31'),
    ("2026-01", '2026-01-01', '2026-01-31'),
    ("2026-02", '2026-02-01', '2026-02-28'),
    ("2026-03", '2026-03-01', '2026-03-31'),
    ("2026-04", '2026-04-01', '2026-04-30'),
    ("2026-05", '2026-05-01', '2026-05-31'),
    ("2026-06", '2026-06-01', '2026-06-30'),
]

# Helper Cloud Masking Function for Sentinel-2
def mask_s2_clouds(image):
    qa = image.select('QA60')
    cloud_bit_mask = 1 << 10
    cirrus_bit_mask = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit_mask).eq(0).And(qa.bitwiseAnd(cirrus_bit_mask).eq(0))
    return image.updateMask(mask).divide(10000)

print("Loaded {} farms from GeoJSON. Starting extraction...".format(len(geojson_data['features'])))

extracted_records = []

for feature in geojson_data['features']:
    farm_id = feature['properties']['farm_id']
    farm_name = feature['properties']['name']
    coords = feature['geometry']['coordinates'][0]
    
    # Create Earth Engine Geometry Polygon
    ee_polygon = ee.Geometry.Polygon(coords)
    print("\nProcessing Farm: {} ({})...".format(farm_name, farm_id))
    
    for month_str, start_m, end_m in months:
        # --- A. Sentinel-2 Optical Indices (NDVI / NDWI / EVI) ---
        s2_collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                         .filterBounds(ee_polygon)
                         .filterDate(start_m, end_m)
                         .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30))
                         .map(mask_s2_clouds))
        
        if s2_collection.size().getInfo() > 0:
            s2_image = s2_collection.median()
            ndvi = s2_image.normalizedDifference(['B8', 'B4']).rename('NDVI')
            ndwi = s2_image.normalizedDifference(['B8', 'B11']).rename('NDWI')
            
            # EVI = 2.5 * ((NIR - Red) / (NIR + 6 * Red - 7.5 * Blue + 1))
            # NIR: B8, Red: B4, Blue: B2. Reflectance is scaled (0-1).
            evi = s2_image.expression(
                '2.5 * ((NIR - RED) / (NIR + 6.0 * RED - 7.5 * BLUE + 1.0))', {
                    'NIR': s2_image.select('B8'),
                    'RED': s2_image.select('B4'),
                    'BLUE': s2_image.select('B2')
                }).rename('EVI')
            
            ndvi_dict = ndvi.reduceRegion(reducer=ee.Reducer.mean(), geometry=ee_polygon, scale=10).getInfo()
            ndwi_dict = ndwi.reduceRegion(reducer=ee.Reducer.mean(), geometry=ee_polygon, scale=10).getInfo()
            evi_dict = evi.reduceRegion(reducer=ee.Reducer.mean(), geometry=ee_polygon, scale=10).getInfo()
            
            ndvi_val = ndvi_dict.get('NDVI') if ndvi_dict else None
            ndwi_val = ndwi_dict.get('NDWI') if ndwi_dict else None
            evi_val = evi_dict.get('EVI') if evi_dict else None
        else:
            ndvi_val, ndwi_val, evi_val = None, None, None
            
        # --- B. Sentinel-1 Microwave SAR (All-Weather Backscatter) ---
        s1_collection = (ee.ImageCollection('COPERNICUS/S1_GRD')
                         .filterBounds(ee_polygon)
                         .filterDate(start_m, end_m)
                         .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
                         .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
                         .filter(ee.Filter.eq('instrumentMode', 'IW')))
        
        if s1_collection.size().getInfo() > 0:
            s1_image = s1_collection.median()
            s1_dict = s1_image.reduceRegion(reducer=ee.Reducer.mean(), geometry=ee_polygon, scale=10).getInfo()
            vv_val = s1_dict.get('VV') if s1_dict else None
            vh_val = s1_dict.get('VH') if s1_dict else None
        else:
            vv_val, vh_val = None, None
            
        # --- C. CHIRPS Precipitation (Meteorological) ---
        chirps = (ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
                  .filterBounds(ee_polygon)
                  .filterDate(start_m, end_m)
                  .select('precipitation'))
        if chirps.size().getInfo() > 0:
            precip_dict = chirps.sum().reduceRegion(reducer=ee.Reducer.sum(), geometry=ee_polygon, scale=5000).getInfo()
            precip_total = precip_dict.get('precipitation', 0.0) if precip_dict else 0.0
        else:
            precip_total = 0.0
            
        # --- D. ERA5 Land Temperature (Meteorological) ---
        era5 = (ee.ImageCollection('ECMWF/ERA5_LAND/HOURLY')
                .filterBounds(ee_polygon)
                .filterDate(start_m, end_m)
                .select('temperature_2m'))
        if era5.size().getInfo() > 0:
            era5_dict = era5.mean().reduceRegion(reducer=ee.Reducer.mean(), geometry=ee_polygon, scale=9000).getInfo()
            temp_mean_k = era5_dict.get('temperature_2m') if era5_dict else None
            temp_mean = temp_mean_k - 273.15 if temp_mean_k is not None else None
        else:
            temp_mean = None
        
        # --- E. Clean up & Log ---
        ndvi_val = round(ndvi_val, 3) if ndvi_val is not None else "Cloud Masked"
        ndwi_val = round(ndwi_val, 3) if ndwi_val is not None else "Cloud Masked"
        evi_val = round(evi_val, 3) if evi_val is not None else "Cloud Masked"
        
        vv_val = round(vv_val, 2) if vv_val is not None else None
        vh_val = round(vh_val, 2) if vh_val is not None else None
        
        if vv_val is not None and vh_val is not None:
            # VH/VV ratio in dB is subtraction
            sar_ratio = round(vh_val - vv_val, 2)
        else:
            sar_ratio = "N/A"
            
        vv_log = vv_val if vv_val is not None else "N/A"
        vh_log = vh_val if vh_val is not None else "N/A"
        precip_total = round(precip_total, 1) if precip_total is not None else 0.0
        temp_mean = round(temp_mean, 1) if temp_mean is not None else 25.0
        
        print("  {} -> NDVI: {}, EVI: {}, NDWI: {}, SAR-VV: {} dB, SAR-Ratio: {} dB, Rain: {} mm".format(
            month_str, ndvi_val, evi_val, ndwi_val, vv_log, sar_ratio, precip_total))
        
        extracted_records.append({
            "farm_id": farm_id,
            "farm_name": farm_name,
            "month": month_str,
            "ndvi": ndvi_val,
            "ndwi": ndwi_val,
            "evi": evi_val,
            "sar_vv": vv_log,
            "sar_vh": vh_log,
            "sar_ratio": sar_ratio,
            "soil_moisture": 0.45 if ndwi_val == "Cloud Masked" else round((ndwi_val + 0.2) / 0.7, 3),
            "temperature": temp_mean,
            "precipitation": precip_total
        })

# Save extracted datasets to CSV
df = pd.DataFrame(extracted_records)
df.to_csv(OUTPUT_CSV_PATH, index=False)
print("\nSuccessfully extracted all satellite and climate datasets to: {}".format(OUTPUT_CSV_PATH))
