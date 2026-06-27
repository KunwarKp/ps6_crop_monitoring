import os
import json
import math
from PIL import Image
import numpy as np

# Configure paths
BASE_DIR = r"C:\Users\singh\Downloads\ps6_crop_monitoring"
GEOJSON_PATH = os.path.join(BASE_DIR, "backend", "data", "farms.geojson")
LISS4_DIR = os.path.join(BASE_DIR, "backend", "data", "R2F01FEB2025071560009600058SSANSTUC00GTDD")
BAND3_PATH = os.path.join(LISS4_DIR, "BAND3.tif") # Red
BAND4_PATH = os.path.join(LISS4_DIR, "BAND4.tif") # NIR
OUTPUT_JSON = os.path.join(BASE_DIR, "backend", "data", "liss4_ndvi.json")

# Metadata constants from R2F01FEB2025071560009600058SSANSTUC00GTDD.meta
PROD_UL_MAP_X = 511286.443084
PROD_UL_MAP_Y = 2243225.000000
RESOLUTION = 5.0

def wgs84_to_utm43(lat, lon):
    """
    Converts WGS84 Lat/Lon to UTM Zone 43N coordinates (Easting, Northing).
    """
    a = 6378137.0
    f = 1.0 / 298.257223563
    b = a * (1.0 - f)
    e2 = (a**2 - b**2) / a**2
    ep2 = (a**2 - b**2) / b**2
    
    k0 = 0.9996
    lon0 = 75.0 # Central meridian for Zone 43
    
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)
    lon0_rad = math.radians(lon0)
    
    N = a / math.sqrt(1.0 - e2 * math.sin(lat_rad)**2)
    T = math.tan(lat_rad)**2
    C = ep2 * math.cos(lat_rad)**2
    A = (lon_rad - lon0_rad) * math.cos(lat_rad)
    
    M = a * (
        (1.0 - e2/4.0 - 3.0*e2**2/64.0 - 5.0*e2**3/256.0) * lat_rad
        - (3.0*e2/8.0 + 3.0*e2**2/32.0 + 45.0*e2**3/1024.0) * math.sin(2.0*lat_rad)
        + (15.0*e2**2/256.0 + 45.0*e2**3/1024.0) * math.sin(4.0*lat_rad)
        - (35.0*e2**3/3072.0) * math.sin(6.0*lat_rad)
    )
    
    x = k0 * N * (
        A + (1.0 - T + C) * A**3 / 6.0
        + (5.0 - 18.0*T + T**2 + 72.0*C - 58.0*ep2) * A**5 / 120.0
    ) + 500000.0
    
    y = k0 * (
        M + N * math.tan(lat_rad) * (
            A**2 / 2.0
            + (5.0 - T + 9.0*C + 4.0*C**2) * A**4 / 24.0
            + (61.0 - 58.0*T + T**2 + 600.0*C - 330.0*ep2) * A**6 / 720.0
        )
    )
    return x, y

def utm_to_pixel(easting, northing):
    """
    Maps UTM Easting/Northing to LISS-IV pixel col/row index.
    """
    col = int((easting - PROD_UL_MAP_X) / RESOLUTION)
    row = int((PROD_UL_MAP_Y - northing) / RESOLUTION)
    return col, row

def point_in_polygon(x, y, poly):
    """
    Ray-casting point-in-polygon algorithm.
    """
    num = len(poly)
    j = num - 1
    c = False
    for i in range(num):
        if ((poly[i][1] > y) != (poly[j][1] > y)) and \
                (x < (poly[j][0] - poly[i][0]) * (y - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]):
            c = not c
        j = i
    return c

def main():
    print("======================================================")
    print("LISS-IV SPATIAL EXTRACTOR AND NDVI HEALTH COMPUTATION")
    print("======================================================")
    
    # 1. Load GeoJSON
    if not os.path.exists(GEOJSON_PATH):
        print("Error: farms.geojson not found.")
        return
    with open(GEOJSON_PATH, "r") as f:
        farms_geojson = json.load(f)
        
    # 2. Open LISS-IV Bands
    if not os.path.exists(BAND3_PATH) or not os.path.exists(BAND4_PATH):
        print("Error: BAND3.tif or BAND4.tif not found in {}".format(LISS4_DIR))
        return
        
    print("Opening BAND3.tif (Red) and BAND4.tif (NIR)...")
    Image.MAX_IMAGE_PIXELS = None
    im_red = Image.open(BAND3_PATH)
    im_nir = Image.open(BAND4_PATH)
    
    results = {}
    
    # 3. Process each farm plot
    for feature in farms_geojson["features"]:
        props = feature["properties"]
        farm_id = props["farm_id"]
        farm_name = props["name"]
        crop_type = props["crop_type"]
        coords = feature["geometry"]["coordinates"][0]
        
        print("\nProcessing {} ({}) - Crop: {}".format(farm_name, farm_id, crop_type))
        
        # Convert all polygon vertices to image pixel coordinates
        pixel_poly = []
        for lon, lat in coords:
            easting, northing = wgs84_to_utm43(lat, lon)
            col, row = utm_to_pixel(easting, northing)
            pixel_poly.append((col, row))
            
        # Get bounding box of the polygon in pixel coordinates
        cols = [p[0] for p in pixel_poly]
        rows = [p[1] for p in pixel_poly]
        min_col, max_col = min(cols), max(cols)
        min_row, max_row = min(rows), max(rows)
        
        print("  Pixel Bounding Box: Col {}-{}, Row {}-{}".format(min_col, max_col, min_row, max_row))
        
        # Crop the bounding boxes from the large tiff to load only that sub-region into memory
        bbox = (min_col, min_row, max_col + 1, max_row + 1)
        red_crop = im_red.crop(bbox)
        nir_crop = im_nir.crop(bbox)
        
        red_arr = np.array(red_crop, dtype=np.float32)
        nir_arr = np.array(nir_crop, dtype=np.float32)
        
        red_values = []
        nir_values = []
        
        # Iterate over bounding box pixels and check if they are inside the polygon
        width = max_col - min_col + 1
        height = max_row - min_row + 1
        
        for r in range(height):
            for c in range(width):
                img_col = min_col + c
                img_row = min_row + r
                
                if point_in_polygon(img_col, img_row, pixel_poly):
                    red_val = red_arr[r, c]
                    nir_val = nir_arr[r, c]
                    
                    # Ignore zero / nodata pixels if any
                    if red_val > 0 and nir_val > 0:
                        red_values.append(red_val)
                        nir_values.append(nir_val)
                        
        if len(red_values) == 0:
            print("  Warning: No pixels found inside the polygon boundary.")
            continue
            
        mean_red = sum(red_values) / len(red_values)
        mean_nir = sum(nir_values) / len(nir_values)
        
        # Calculate NDVI
        ndvi = (mean_nir - mean_red) / (mean_nir + mean_red) if (mean_nir + mean_red) > 0 else 0.0
        
        print("  Extracted Pixels: {}".format(len(red_values)))
        print("  Mean Red DN: {:.1f}, Mean NIR DN: {:.1f}".format(mean_red, mean_nir))
        print("  Calculated LISS-IV NDVI: {:.4f}".format(ndvi))
        
        results[farm_id] = {
            "farm_name": farm_name,
            "crop_type": crop_type,
            "mean_red_dn": float(round(mean_red, 1)),
            "mean_nir_dn": float(round(mean_nir, 1)),
            "liss4_ndvi": float(round(ndvi, 3)),
            "date": "2025-02-01"
        }
        
    # Write output to JSON file
    with open(OUTPUT_JSON, "w") as f:
        json.dump(results, f, indent=4)
        
    print("\n======================================================")
    print("SUCCESS: Saved LISS-IV computed NDVI to {}".format(OUTPUT_JSON))
    print("======================================================")

if __name__ == "__main__":
    main()
