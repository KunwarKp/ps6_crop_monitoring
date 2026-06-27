// Constants for month mapping
const MONTHS_LIST = [
    "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
    "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"
];

const MONTH_LABELS = [
    "Jul 2025", "Aug 2025", "Sep 2025", "Oct 2025", "Nov 2025", "Dec 2025",
    "Jan 2026", "Feb 2026", "Mar 2026", "Apr 2026", "May 2026", "Jun 2026"
];

// Crop definitions & colors
const CROP_METADATA = {
    "Cotton": { color: "#eab308", class: "dot-cotton" },
    "Soybean": { color: "#10b981", class: "dot-soybean" },
    "Sugarcane": { color: "#22c55e", class: "dot-sugarcane" },
    "Pigeonpea (Tur)": { color: "#a855f7", class: "dot-pigeonpea" },
    "Maize": { color: "#f97316", class: "dot-maize" }
};

// Global variables
let map;
let geojsonLayer;
let farmsData = [];
let selectedFarmId = null;
let historyChart = null;
let actualFarmParams = {}; // Cache default/actual values from June 2026

// Map Initialization
function initMap() {
    // Tile Layers
    const darkMatter = L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
        maxZoom: 20
    });
    
    const satellite = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
        attribution: 'Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, GeoEye, IGN, and the GIS User Community',
        maxZoom: 18
    });

    // Initialize Map centered on Maharashtra region coordinates
    map = L.map('map', {
        center: [19.872, 75.341],
        zoom: 14,
        layers: [darkMatter]
    });

    // Add Layer Control
    L.control.layers({
        "Dark Matter": darkMatter,
        "Satellite Imagery": satellite
    }, null, { position: 'topright' }).addTo(map);
}

// Get Color based on Crop Type
function getColorForCrop(crop) {
    return CROP_METADATA[crop] ? CROP_METADATA[crop].color : "#6366f1";
}

// Style GeoJSON Features
function styleFeature(feature) {
    const crop = feature.properties.crop_type;
    const color = getColorForCrop(crop);
    return {
        fillColor: color,
        weight: 2,
        opacity: 0.85,
        color: color,
        fillOpacity: 0.35
    };
}

// Handle GeoJSON Feature Binding & Hover
function onEachFeature(feature, layer) {
    const props = feature.properties;
    
    // Popup Layout
    const popupContent = `
        <div class="popup-details">
            <h4>${props.name}</h4>
            <p>Crop Type: <strong>${props.crop_type}</strong></p>
            <p>Area: <strong>${props.area_ha} ha</strong></p>
        </div>
    `;
    layer.bindPopup(popupContent);

    layer.on({
        mouseover: function(e) {
            const l = e.target;
            l.setStyle({
                fillOpacity: 0.55,
                weight: 3,
                color: "#ffffff"
            });
            if (!L.Browser.ie && !L.Browser.opera && !L.Browser.edge) {
                l.bringToFront();
            }
        },
        mouseout: function(e) {
            geojsonLayer.resetStyle(e.target);
            // Re-highlight if this is the selected farm
            if (selectedFarmId && e.target.feature.properties.farm_id === selectedFarmId) {
                e.target.setStyle({
                    weight: 3,
                    color: "#6366f1",
                    fillOpacity: 0.45
                });
            }
        },
        click: function(e) {
            document.getElementById("farm-select").value = props.farm_id;
            selectFarm(props.farm_id);
        }
    });
}

// Fetch and Render Farms GeoJSON
async function loadFarms() {
    try {
        const response = await fetch('/api/farms');
        if (!response.ok) throw new Error("Failed to load farms GeoJSON data.");
        
        const geojson = await response.json();
        farmsData = geojson.features;

        // Populate dropdown
        const select = document.getElementById("farm-select");
        farmsData.forEach(feature => {
            const opt = document.createElement("option");
            opt.value = feature.properties.farm_id;
            opt.textContent = feature.properties.name;
            select.appendChild(opt);
        });

        // Add to map
        geojsonLayer = L.geoJSON(geojson, {
            style: styleFeature,
            onEachFeature: onEachFeature
        }).addTo(map);

        // Adjust map to fit boundaries
        map.fitBounds(geojsonLayer.getBounds(), { padding: [50, 50] });

    } catch (err) {
        console.error("Error loading farms:", err);
    }
}

// Select and focus on a farm
async function selectFarm(farmId) {
    if (!farmId) return;
    selectedFarmId = farmId;

    // Show dashboard and hide placeholder
    document.getElementById("no-farm-placeholder").classList.add("hidden");
    document.getElementById("farm-dashboard").classList.remove("hidden");

    // Reset outline styling for all map features and highlight selected
    geojsonLayer.eachLayer(layer => {
        geojsonLayer.resetStyle(layer);
        if (layer.feature.properties.farm_id === farmId) {
            layer.setStyle({
                weight: 3,
                color: "#6366f1", // Neon blue/purple border
                fillOpacity: 0.45
            });
            // Zoom/pan map to plot
            map.fitBounds(layer.getBounds(), { padding: [100, 100] });
        }
    });

    // Find farm properties
    const farmFeature = farmsData.find(f => f.properties.farm_id === farmId);
    if (farmFeature) {
        const props = farmFeature.properties;
        document.getElementById("farm-name").textContent = props.name;
        document.getElementById("farm-area").textContent = props.area_ha.toFixed(2);
        
        // Calculate coordinate center for display
        const coords = farmFeature.geometry.coordinates[0];
        let latSum = 0, lonSum = 0;
        coords.forEach(pt => { lonSum += pt[0]; latSum += pt[1]; });
        const latCenter = (latSum / coords.length).toFixed(5);
        const lonCenter = (lonSum / coords.length).toFixed(5);
        document.getElementById("farm-coords").textContent = `${latCenter}° N, ${lonCenter}° E`;
    }

    // Load actual parameters for June 2026 to populate Simulator
    await loadActualParameters(farmId);
    
    // Load historical time series and render chart
    await loadAndRenderTimeSeries(farmId);

    // Call advisory endpoint
    await updateAdvisory(farmId);
}

// Get defaults from June 2026 data
async function loadActualParameters(farmId) {
    try {
        const response = await fetch(`/api/time_series/${farmId}`);
        if (!response.ok) throw new Error("Failed to load time series.");
        const data = await response.json();
        
        // Find June 2026 record
        const juneRecord = data.find(r => r.month === "2026-06") || data[data.length - 1];
        
        if (juneRecord) {
            actualFarmParams = {
                monthIdx: 11, // June 2026
                soilMoisture: Math.round(juneRecord.soil_moisture * 100),
                temperature: Math.round(juneRecord.temperature),
                rainForecasted: juneRecord.precipitation > 40 ? 1 : 0
            };
            
            // Set slider controls to actuals
            resetSimulatorInputs();
        }
    } catch (err) {
        console.error("Error loading actual parameters:", err);
    }
}

// Reset Simulator UI inputs to actual June 2026 values
function resetSimulatorInputs() {
    document.getElementById("sim-month").value = actualFarmParams.monthIdx;
    document.getElementById("sim-month-val").textContent = MONTH_LABELS[actualFarmParams.monthIdx];

    document.getElementById("sim-soil-moisture").value = actualFarmParams.soilMoisture;
    document.getElementById("sim-soil-moisture-val").textContent = `${actualFarmParams.soilMoisture}%`;

    document.getElementById("sim-temp").value = actualFarmParams.temperature;
    document.getElementById("sim-temp-val").textContent = `${actualFarmParams.temperature}°C`;

    document.getElementById("sim-rain").checked = actualFarmParams.rainForecasted === 1;
}

// Fetch advisory status and update cards & progress bars
async function updateAdvisory(farmId) {
    if (!farmId) return;

    // Get current slider values
    const monthIdx = parseInt(document.getElementById("sim-month").value);
    const monthStr = MONTHS_LIST[monthIdx];
    const soilMoistureVal = parseFloat(document.getElementById("sim-soil-moisture").value) / 100;
    const tempVal = parseFloat(document.getElementById("sim-temp").value);
    const rainVal = document.getElementById("sim-rain").checked ? 1 : 0;

    try {
        // Query advisory endpoint with simulation overrides
        const url = `/api/advisory/${farmId}?month=${monthStr}&soil_moisture=${soilMoistureVal}&temperature=${tempVal}&rain_forecasted=${rainVal}`;
        const response = await fetch(url);
        if (!response.ok) throw new Error("Advisory calculation failed.");
        const result = await response.json();

        // 1. Update Crop Type and Growth Stage
        document.getElementById("predicted-crop-name").textContent = result.crop_type;
        document.getElementById("crop-growth-stage").textContent = result.growth_stage;

        // Dynamically style the Crop Card indicator color border based on prediction
        const cropCard = document.querySelector(".crop-card");
        if (cropCard) {
            const cropColor = getColorForCrop(result.crop_type);
            cropCard.style.borderLeftColor = cropColor;
        }

        // 1.0 Update LISS-IV NDVI
        const liss4El = document.getElementById("farm-liss4-ndvi");
        if (result.liss4_data && liss4El) {
            liss4El.innerHTML = `<strong style="color: #22c55e;">${result.liss4_data.liss4_ndvi.toFixed(3)}</strong> <span style="font-size: 10px; color: #64748b;">(from Feb-2025 LISS-IV)</span>`;
        } else if (liss4El) {
            liss4El.textContent = "N/A";
        }

        // 1.1 Update Water Balance Metrics (FAO-56)
        if (result.water_balance) {
            const wb = result.water_balance;
            document.getElementById("wb-et0").textContent = wb.et0_daily.toFixed(2);
            document.getElementById("wb-kc").textContent = wb.kc.toFixed(2);
            document.getElementById("wb-etc").textContent = wb.etc_daily.toFixed(2);
            document.getElementById("wb-etc-8day").textContent = wb.etc_8day.toFixed(1);
            document.getElementById("wb-eff-rain").textContent = wb.effective_rain_8day.toFixed(1);
            document.getElementById("wb-sm-contrib").textContent = wb.soil_moisture_contribution.toFixed(1);
            document.getElementById("wb-deficit").textContent = wb.water_deficit_8day.toFixed(1);

            // Deficit progress bar logic (scale from 0 to 30mm for visualization)
            const deficitMax = 30; 
            const percentage = Math.min(100, Math.max(0, (wb.water_deficit_8day / deficitMax) * 100));
            const fill = document.getElementById("deficit-progress-fill");
            if (fill) {
                fill.style.width = `${percentage}%`;
                if (wb.water_deficit_8day > 12.0) {
                    fill.style.background = 'var(--advisory-red)';
                } else if (wb.water_deficit_8day > 0) {
                    fill.style.background = 'var(--advisory-yellow)';
                } else {
                    fill.style.background = 'var(--advisory-green)';
                }
            }

            // Description logic
            const descEl = document.getElementById("deficit-desc");
            if (descEl) {
                if (result.growth_stage === "Fallow" || result.growth_stage === "Harvest") {
                    descEl.textContent = `Crop is in '${result.growth_stage}' stage. Deficit calculations are inactive.`;
                } else if (wb.water_deficit_8day > 12.0) {
                    descEl.textContent = `High deficit detected (${wb.water_deficit_8day.toFixed(1)} mm). Irrigation is strongly recommended.`;
                } else if (wb.water_deficit_8day > 0) {
                    descEl.textContent = `Moderate deficit (${wb.water_deficit_8day.toFixed(1)} mm). Levels are manageable.`;
                } else {
                    descEl.textContent = `No water deficit. Supply matches or exceeds evapotranspiration demand.`;
                }
            }
        }

        // 1.2 Update Moisture Stress Indices (VCI & SMI)
        if (result.moisture_stress) {
            const ms = result.moisture_stress;
            
            // Values text
            document.getElementById("vci-value").textContent = `${ms.vci.toFixed(1)}%`;
            document.getElementById("smi-value").textContent = `${ms.smi.toFixed(1)}%`;
            
            // Fills
            document.getElementById("vci-bar-fill").style.width = `${ms.vci}%`;
            document.getElementById("smi-bar-fill").style.width = `${ms.smi}%`;
            
            // Badges and colors
            const badge = document.getElementById("stress-status-badge");
            const box = document.getElementById("stress-status-box");
            if (badge && box) {
                badge.textContent = ms.stress_status;
                
                // Reset classes/styles
                badge.className = "badge";
                box.style.borderColor = "rgba(255,255,255,0.08)";
                box.style.background = "rgba(255,255,255,0.03)";
                
                if (ms.stress_status === "Severe Stress") {
                    badge.style.backgroundColor = "rgba(239, 68, 68, 0.15)";
                    badge.style.color = "var(--advisory-red)";
                    badge.style.border = "1px solid rgba(239, 68, 68, 0.3)";
                    box.style.borderColor = "rgba(239, 68, 68, 0.3)";
                    box.style.background = "rgba(239, 68, 68, 0.04)";
                    
                    // Stress color fill adjustments
                    document.getElementById("vci-bar-fill").style.backgroundColor = "var(--advisory-red)";
                    document.getElementById("smi-bar-fill").style.backgroundColor = "var(--advisory-red)";
                } else if (ms.stress_status === "Moderate Stress") {
                    badge.style.backgroundColor = "rgba(234, 179, 8, 0.15)";
                    badge.style.color = "var(--advisory-yellow)";
                    badge.style.border = "1px solid rgba(234, 179, 8, 0.3)";
                    box.style.borderColor = "rgba(234, 179, 8, 0.3)";
                    box.style.background = "rgba(234, 179, 8, 0.03)";
                    
                    document.getElementById("vci-bar-fill").style.backgroundColor = "var(--advisory-yellow)";
                    document.getElementById("smi-bar-fill").style.backgroundColor = "var(--advisory-yellow)";
                } else {
                    badge.style.backgroundColor = "rgba(34, 197, 94, 0.15)";
                    badge.style.color = "var(--advisory-green)";
                    badge.style.border = "1px solid rgba(34, 197, 94, 0.3)";
                    
                    document.getElementById("vci-bar-fill").style.backgroundColor = "var(--advisory-green)";
                    document.getElementById("smi-bar-fill").style.backgroundColor = "#3b82f6";
                }
            }
        }

        // 2. Render probabilities list
        const probContainer = document.getElementById("crop-probs-container");
        probContainer.innerHTML = "";
        
        // Sort crops by probability descending
        const sortedProbs = Object.entries(result.crop_type_probabilities)
            .sort((a, b) => b[1] - a[1]);

        sortedProbs.forEach(([crop, prob]) => {
            const meta = CROP_METADATA[crop] || { color: "#6366f1", class: "" };
            const percentage = Math.round(prob * 100);

            const row = document.createElement("div");
            row.className = "prob-row";
            row.innerHTML = `
                <div class="prob-info">
                    <span class="prob-name">
                        <span class="legend-color ${meta.class}" style="background-color: ${meta.color}"></span> ${crop}
                    </span>
                    <span class="prob-value">${percentage}%</span>
                </div>
                <div class="prob-bar-track">
                    <div class="prob-bar-fill" style="width: ${percentage}%; background-color: ${meta.color}"></div>
                </div>
            `;
            probContainer.appendChild(row);
        });

        // 3. Update Advisory Alert Card
        const advisoryCard = document.getElementById("advisory-card");
        const badge = document.getElementById("advisory-badge");
        const action = document.getElementById("advisory-action");
        const desc = document.getElementById("advisory-description");
        const icon = document.getElementById("advisory-icon");

        // Remove previous status classes
        advisoryCard.className = "advisory-card";

        const rec = result.irrigation_advisory;
        if (rec === "Irrigate Now") {
            advisoryCard.classList.add("status-irrigate");
            badge.textContent = "Critical Alert";
            action.textContent = "Irrigate Now";
            desc.textContent = `Soil moisture is low (${Math.round(soilMoistureVal * 100)}%) and the crop is in active '${result.growth_stage}' stage. Immediate irrigation required.`;
            icon.className = "fa-solid fa-droplet-slash";
        } else if (rec === "Postpone Irrigation") {
            advisoryCard.classList.add("status-postpone");
            badge.textContent = "Precautionary Alert";
            action.textContent = "Postpone Irrigation";
            desc.textContent = "Rain forecasted in the area within 24 hours. Postpone scheduled irrigation to prevent soil erosion and water wastage.";
            icon.className = "fa-solid fa-cloud-rain";
        } else {
            advisoryCard.classList.add("status-none");
            badge.textContent = "Optimal Status";
            action.textContent = "No Action Needed";
            if (result.growth_stage === "Fallow" || result.growth_stage === "Harvest") {
                desc.textContent = `Crop is in '${result.growth_stage}' stage. Irrigation is not required at this time.`;
            } else {
                desc.textContent = `Soil moisture levels (${Math.round(soilMoistureVal * 100)}%) are adequate for the '${result.growth_stage}' phase. Continue monitoring.`;
            }
            icon.className = "fa-solid fa-circle-check";
        }

    } catch (err) {
        console.error("Error updating advisory:", err);
    }
}

// Fetch and Render 12-Month Historical Phenology Chart
async function loadAndRenderTimeSeries(farmId) {
    try {
        const response = await fetch(`/api/time_series/${farmId}`);
        if (!response.ok) throw new Error("Failed to load time series data.");
        const data = await response.json();

        // Extract values
        const labels = data.map(r => {
            const matchIndex = MONTHS_LIST.indexOf(r.month);
            return matchIndex !== -1 ? MONTH_LABELS[matchIndex].split(" ")[0] : r.month;
        });
        
        const ndviVals = data.map(r => r.ndvi);
        const ndwiVals = data.map(r => r.ndwi);
        const soilMoistureVals = data.map(r => r.soil_moisture);
        const precipitationVals = data.map(r => r.precipitation);

        // Reset chart
        if (historyChart) {
            historyChart.destroy();
        }

        const ctx = document.getElementById("historyChart").getContext("2d");
        historyChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'NDVI (Veg Index)',
                        data: ndviVals,
                        borderColor: '#22c55e',
                        backgroundColor: 'rgba(34, 197, 94, 0.05)',
                        borderWidth: 2.5,
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'NDWI (Water Index)',
                        data: ndwiVals,
                        borderColor: '#06b6d4',
                        backgroundColor: 'rgba(6, 182, 212, 0.05)',
                        borderWidth: 2.5,
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Soil Moisture',
                        data: soilMoistureVals,
                        borderColor: '#e2e8f0',
                        borderWidth: 2,
                        borderDash: [5, 5],
                        fill: false,
                        tension: 0.3,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Rainfall (mm)',
                        data: precipitationVals,
                        type: 'bar',
                        backgroundColor: 'rgba(59, 130, 246, 0.12)',
                        borderColor: 'rgba(59, 130, 246, 0.25)',
                        borderWidth: 1,
                        yAxisID: 'y1',
                        barPercentage: 0.6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top',
                        labels: {
                            color: '#94a3b8',
                            boxWidth: 10,
                            font: { size: 10, family: 'Outfit' }
                        }
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        backgroundColor: 'rgba(15, 23, 42, 0.9)',
                        borderColor: 'rgba(255,255,255,0.08)',
                        borderWidth: 1,
                        titleColor: '#ffffff',
                        bodyColor: '#cbd5e1',
                        titleFont: { family: 'Outfit', weight: 'bold' },
                        bodyFont: { family: 'Outfit' }
                    }
                },
                scales: {
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        min: -0.2,
                        max: 1.0,
                        grid: { color: 'rgba(255, 255, 255, 0.04)' },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'Outfit', size: 10 }
                        },
                        title: {
                            display: true,
                            text: 'Index / Moisture',
                            color: '#94a3b8',
                            font: { family: 'Outfit', size: 10, weight: 'bold' }
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        min: 0,
                        max: 300,
                        grid: { drawOnChartArea: false },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'Outfit', size: 10 }
                        },
                        title: {
                            display: true,
                            text: 'Rainfall (mm)',
                            color: '#94a3b8',
                            font: { family: 'Outfit', size: 10, weight: 'bold' }
                        }
                    },
                    x: {
                        grid: { display: false },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'Outfit', size: 10 }
                        }
                    }
                }
            }
        });

    } catch (err) {
        console.error("Error loading time series chart:", err);
    }
}

// Add event listeners for UI controls
function setupEventListeners() {
    // Farm Select Dropdown
    document.getElementById("farm-select").addEventListener("change", (e) => {
        selectFarm(e.target.value);
    });

    // Month Slider
    const monthSlider = document.getElementById("sim-month");
    monthSlider.addEventListener("input", (e) => {
        const val = parseInt(e.target.value);
        document.getElementById("sim-month-val").textContent = MONTH_LABELS[val];
        updateAdvisory(selectedFarmId);
    });

    // Soil Moisture Slider
    const moistureSlider = document.getElementById("sim-soil-moisture");
    moistureSlider.addEventListener("input", (e) => {
        document.getElementById("sim-soil-moisture-val").textContent = `${e.target.value}%`;
        updateAdvisory(selectedFarmId);
    });

    // Temperature Slider
    const tempSlider = document.getElementById("sim-temp");
    tempSlider.addEventListener("input", (e) => {
        document.getElementById("sim-temp-val").textContent = `${e.target.value}°C`;
        updateAdvisory(selectedFarmId);
    });

    // Rain Forecast checkbox toggle
    document.getElementById("sim-rain").addEventListener("change", () => {
        updateAdvisory(selectedFarmId);
    });

    // Reset button
    document.getElementById("reset-sim-btn").addEventListener("click", () => {
        resetSimulatorInputs();
        updateAdvisory(selectedFarmId);
    });
}

// DOM Content Loaded Handler
document.addEventListener("DOMContentLoaded", () => {
    initMap();
    loadFarms();
    setupEventListeners();
});
