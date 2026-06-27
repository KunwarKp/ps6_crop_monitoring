import os
import json
import csv
import random

def generate_data():
    # Define coordinates around Lat 19.87, Lon 75.34 (Maharashtra, India)
    # Creating 5 distinct farm plots. Let's define centers around Aurangabad (Chhatrapati Sambhajinagar), Maharashtra
    farms_data = [
        {
            "id": "farm_001",
            "name": "Siddheshwar Farm",
            "crop_type": "Cotton",
            "center": (75.335, 19.865),
            "dx": 0.003,
            "dy": 0.002
        },
        {
            "id": "farm_002",
            "name": "Kalyani Estate",
            "crop_type": "Soybean",
            "center": (75.341, 19.868),
            "dx": 0.002,
            "dy": 0.003
        },
        {
            "id": "farm_003",
            "name": "Ganesh Krishi",
            "crop_type": "Sugarcane",
            "center": (75.345, 19.872),
            "dx": 0.0025,
            "dy": 0.0025
        },
        {
            "id": "farm_004",
            "name": "Sai Krupa Farm",
            "crop_type": "Pigeonpea (Tur)",
            "center": (75.337, 19.876),
            "dx": 0.0035,
            "dy": 0.002
        },
        {
            "id": "farm_005",
            "name": "Vitthal Agri",
            "crop_type": "Maize",
            "center": (75.343, 19.879),
            "dx": 0.002,
            "dy": 0.002
        }
    ]

    # Generate polygons for each farm in EPSG:4326 (WGS 84)
    geojson_features = []
    for farm in farms_data:
        lon, lat = farm["center"]
        dx, dy = farm["dx"], farm["dy"]
        
        # Simple rectangular plots
        coordinates = [
            [lon - dx/2, lat - dy/2],
            [lon + dx/2, lat - dy/2],
            [lon + dx/2, lat + dy/2],
            [lon - dx/2, lat + dy/2],
            [lon - dx/2, lat - dy/2]  # close polygon
        ]
        
        feature = {
            "type": "Feature",
            "properties": {
                "farm_id": farm["id"],
                "name": farm["name"],
                "crop_type": farm["crop_type"],
                "area_ha": round((dx * 111000) * (dy * 111000) / 10000, 2)  # Area in Hectares (approx)
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [coordinates]
            }
        }
        geojson_features.append(feature)

    geojson_data = {
        "type": "FeatureCollection",
        "crs": {
            "type": "name",
            "properties": {
                "name": "urn:ogc:def:crs:OGC:1.3:CRS84"
            }
        },
        "features": geojson_features
    }

    # Ensure backend data directory exists and write farms.geojson
    backend_data_dir = "c:/Users/singh/Downloads/ps6_crop_monitoring/backend/data"
    if not os.path.exists(backend_data_dir):
        os.makedirs(backend_data_dir)
    
    geojson_path = os.path.join(backend_data_dir, "farms.geojson")
    with open(geojson_path, "w") as f:
        json.dump(geojson_data, f, indent=4)
    print("Saved farms geojson to {}".format(geojson_path))

    # Create 12-month historical time series (representing one crop cycle, monthly indices)
    # Months: July 2025 to June 2026 (12 months)
    months = [
        "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
        "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"
    ]

    time_series_rows = []

    for farm in farms_data:
        farm_id = farm["id"]
        crop = farm["crop_type"]
        
        for i, month in enumerate(months):
            # Model precipitation and average temperature for Maharashtra
            # Monsoon (Jun-Sep), Winter (Oct-Jan), Summer (Feb-May)
            if month in ["2025-07", "2025-08"]:
                precip = random.uniform(180.0, 300.0)
                temp = random.uniform(24.0, 28.0)
                soil_moist = random.uniform(0.7, 0.9)
            elif month in ["2025-09", "2025-10"]:
                precip = random.uniform(80.0, 180.0)
                temp = random.uniform(26.0, 30.0)
                soil_moist = random.uniform(0.5, 0.8)
            elif month in ["2025-11", "2025-12", "2026-01"]:
                precip = random.uniform(5.0, 30.0)
                temp = random.uniform(20.0, 25.0)
                soil_moist = random.uniform(0.3, 0.6)
            elif month in ["2026-02", "2026-03"]:
                precip = random.uniform(0.0, 10.0)
                temp = random.uniform(28.0, 34.0)
                soil_moist = random.uniform(0.2, 0.4)
            else: # Apr, May, Jun
                if month == "2026-06":
                    precip = random.uniform(50.0, 150.0)
                    temp = random.uniform(30.0, 35.0)
                    soil_moist = random.uniform(0.3, 0.6)
                else:
                    precip = random.uniform(0.0, 5.0)
                    temp = random.uniform(35.0, 40.0)
                    soil_moist = random.uniform(0.1, 0.3)
            
            # NDVI and NDWI profiles depending on crop growth cycles in Maharashtra (Kharif/Rabi/Annual)
            if crop == "Soybean":
                # Short crop: sown June/July, harvested Oct/Nov
                if i <= 1: # Jul-Aug: growth
                    ndvi = 0.15 + i * 0.25 + random.uniform(-0.05, 0.05)
                    ndwi = -0.1 + i * 0.2 + random.uniform(-0.05, 0.05)
                elif i <= 3: # Sep-Oct: peak
                    ndvi = 0.70 + random.uniform(-0.05, 0.05)
                    ndwi = 0.35 + random.uniform(-0.05, 0.05)
                elif i == 4: # Nov: harvest
                    ndvi = 0.40 + random.uniform(-0.05, 0.05)
                    ndwi = 0.05 + random.uniform(-0.05, 0.05)
                else: # Dec-Jun: fallow / dry soil
                    ndvi = 0.15 + random.uniform(-0.05, 0.05)
                    ndwi = -0.15 + random.uniform(-0.05, 0.05)
            elif crop == "Cotton":
                # Medium crop: sown June/July, harvested Dec/Jan
                if i <= 2: # Jul-Sep: growth
                    ndvi = 0.15 + i * 0.18 + random.uniform(-0.05, 0.05)
                    ndwi = -0.1 + i * 0.15 + random.uniform(-0.05, 0.05)
                elif i <= 5: # Oct-Dec: peak / boll formation
                    ndvi = 0.75 + random.uniform(-0.05, 0.05)
                    ndwi = 0.4 + random.uniform(-0.05, 0.05)
                elif i == 6: # Jan: harvest
                    ndvi = 0.35 + random.uniform(-0.05, 0.05)
                    ndwi = 0.0 + random.uniform(-0.05, 0.05)
                else: # Feb-Jun: fallow
                    ndvi = 0.15 + random.uniform(-0.05, 0.05)
                    ndwi = -0.15 + random.uniform(-0.05, 0.05)
            elif crop == "Sugarcane":
                # Long crop: ~12 months, relatively green year-round
                if i <= 3: # Jul-Oct: growth
                    ndvi = 0.3 + i * 0.1 + random.uniform(-0.05, 0.05)
                    ndwi = 0.1 + i * 0.08 + random.uniform(-0.05, 0.05)
                elif i <= 8: # Nov-Mar: peak
                    ndvi = 0.75 + random.uniform(-0.05, 0.05)
                    ndwi = 0.4 + random.uniform(-0.05, 0.05)
                else: # Apr-Jun: post-harvest / early growth
                    ndvi = 0.4 + random.uniform(-0.05, 0.05)
                    ndwi = 0.1 + random.uniform(-0.05, 0.05)
            elif crop == "Pigeonpea (Tur)":
                # Long-duration Kharif: sown Jun/Jul, harvested Jan/Feb
                if i <= 3: # Jul-Oct: vegetative
                    ndvi = 0.15 + i * 0.15 + random.uniform(-0.05, 0.05)
                    ndwi = -0.1 + i * 0.12 + random.uniform(-0.05, 0.05)
                elif i <= 6: # Nov-Jan: peak flowering
                    ndvi = 0.70 + random.uniform(-0.05, 0.05)
                    ndwi = 0.35 + random.uniform(-0.05, 0.05)
                elif i == 7: # Feb: harvest
                    ndvi = 0.30 + random.uniform(-0.05, 0.05)
                    ndwi = -0.05 + random.uniform(-0.05, 0.05)
                else: # Mar-Jun: fallow
                    ndvi = 0.15 + random.uniform(-0.05, 0.05)
                    ndwi = -0.15 + random.uniform(-0.05, 0.05)
            else: # Maize
                # Kharif maize: sown Jun/Jul, harvested Sep/Oct
                if i <= 1: # Jul-Aug: growth
                    ndvi = 0.20 + i * 0.25 + random.uniform(-0.05, 0.05)
                    ndwi = -0.05 + i * 0.20 + random.uniform(-0.05, 0.05)
                elif i <= 2: # Sep: peak
                    ndvi = 0.78 + random.uniform(-0.05, 0.05)
                    ndwi = 0.45 + random.uniform(-0.05, 0.05)
                elif i == 3: # Oct: harvest
                    ndvi = 0.30 + random.uniform(-0.05, 0.05)
                    ndwi = -0.05 + random.uniform(-0.05, 0.05)
                else: # Nov-Jun: fallow
                    ndvi = 0.15 + random.uniform(-0.05, 0.05)
                    ndwi = -0.15 + random.uniform(-0.05, 0.05)
            
            # Clip variables strictly to the defined ranges
            ndvi = max(0.1, min(0.85, round(ndvi, 3)))
            ndwi = max(-0.2, min(0.5, round(ndwi, 3)))
            soil_moist = max(0.1, min(0.9, round(soil_moist, 3)))
            temp = max(20.0, min(40.0, round(temp, 1)))
            precip = max(0.0, min(300.0, round(precip, 1)))
            
            # Synthesize EVI and SAR ratio
            evi = ndvi * 0.85 + random.uniform(-0.04, 0.04)
            evi = max(0.05, min(0.8, round(evi, 3)))
            
            vv = -12.0 + soil_moist * 6.0 + random.uniform(-0.8, 0.8)
            vh = -20.0 + soil_moist * 5.0 + random.uniform(-1.0, 1.0)
            sar_ratio = round(vh - vv, 2)
            
            time_series_rows.append({
                "farm_id": farm_id,
                "month": month,
                "ndvi": ndvi,
                "ndwi": ndwi,
                "evi": evi,
                "sar_vv": round(vv, 2),
                "sar_vh": round(vh, 2),
                "sar_ratio": sar_ratio,
                "soil_moisture": soil_moist,
                "temperature": temp,
                "precipitation": precip
            })

    # Ensure backend data directory exists and write time_series.csv
    csv_path = os.path.join(backend_data_dir, "time_series.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["farm_id", "month", "ndvi", "ndwi", "evi", "sar_vv", "sar_vh", "sar_ratio", "soil_moisture", "temperature", "precipitation"])
        writer.writeheader()
        writer.writerows(time_series_rows)
    print("Saved timeseries data to {}".format(csv_path))

if __name__ == "__main__":
    generate_data()
