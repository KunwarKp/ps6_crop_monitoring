// Global variables for dashboard state
let selectedFarmId = null;
let selectedFarmProperties = null;
let farmTimeSeriesData = [];
let trendsChart = null;

// Initialize event listeners when DOM content is loaded
document.addEventListener("DOMContentLoaded", () => {
    initSliders();
    initAdvisoryButton();
});

// Sync slider values with UI text labels
function initSliders() {
    const soilMoistureSlider = document.getElementById("param-soil-moisture");
    const valSoilMoisture = document.getElementById("val-soil-moisture");
    
    soilMoistureSlider.addEventListener("input", (e) => {
        valSoilMoisture.textContent = parseFloat(e.target.value).toFixed(2);
    });

    const tempSlider = document.getElementById("param-temperature");
    const valTemp = document.getElementById("val-temperature");
    
    tempSlider.addEventListener("input", (e) => {
        valTemp.textContent = parseFloat(e.target.value).toFixed(1) + "°C";
    });

    // When month selection changes, auto-fill parameters from historical data
    const monthSelect = document.getElementById("param-month");
    monthSelect.addEventListener("change", (e) => {
        prefillParametersForMonth(e.target.value);
    });
}

// Set slider and checkbox states based on the historical data for selected month
function prefillParametersForMonth(monthStr) {
    if (!farmTimeSeriesData || farmTimeSeriesData.length === 0) return;
    
    // Find data row matching the month
    const dataRow = farmTimeSeriesData.find(row => row.month === monthStr);
    if (dataRow) {
        // Update Soil Moisture
        const smSlider = document.getElementById("param-soil-moisture");
        smSlider.value = dataRow.soil_moisture;
        document.getElementById("val-soil-moisture").textContent = parseFloat(dataRow.soil_moisture).toFixed(2);

        // Update Temperature
        const tempSlider = document.getElementById("param-temperature");
        tempSlider.value = dataRow.temperature;
        document.getElementById("val-temperature").textContent = parseFloat(dataRow.temperature).toFixed(1) + "°C";

        // Update Rain Forecasted (Default check if precipitation > 40mm)
        const rainToggle = document.getElementById("param-rain");
        const isRainy = dataRow.precipitation > 40.0;
        rainToggle.checked = isRainy;
    }
}

// Function called from map.js when a farm polygon is clicked
function selectFarm(farmId, properties) {
    selectedFarmId = farmId;
    selectedFarmProperties = properties;

    // Show dashboard and hide placeholder
    document.getElementById("placeholder-panel").classList.add("hidden");
    document.getElementById("dashboard-panel").classList.remove("hidden");
    
    // Reset Advisory results panel
    document.getElementById("advisory-result-panel").classList.add("hidden");

    // Update metadata in UI
    document.getElementById("farm-name").textContent = properties.name;
    document.getElementById("farm-id-display").textContent = `ID: ${properties.farm_id}`;
    document.getElementById("farm-area").textContent = `${properties.area_ha.toFixed(2)} ha`;
    document.getElementById("farm-base-crop").textContent = properties.crop_type;

    // Style the badge based on crop type
    const badge = document.getElementById("farm-crop-badge");
    badge.textContent = properties.crop_type;
    badge.className = "px-3 py-1 text-sm font-semibold rounded-full " + getCropBadgeStyle(properties.crop_type);

    // Fetch historical time series
    fetch(`/api/time_series/${farmId}`)
        .then(response => {
            if (!response.ok) throw new Error("Failed to fetch time series");
            return response.json();
        })
        .then(data => {
            farmTimeSeriesData = data;
            
            // Render trends chart
            renderTrendsChart(data);

            // Pre-fill parameters with the latest month (June 2026 or whichever is last)
            const monthSelect = document.getElementById("param-month");
            if (data.length > 0) {
                // Set default month to June 2026 (index 11) or the last month in data
                const defaultMonth = data[data.length - 1].month;
                monthSelect.value = defaultMonth;
                prefillParametersForMonth(defaultMonth);
            }
        })
        .catch(err => {
            console.error("Error loading time series:", err);
            alert("Error loading time series data for this farm.");
        });
}

// Get tailwind style for crop badge
function getCropBadgeStyle(crop) {
    switch (crop) {
        case "Cotton": return "bg-purple-100 text-purple-800";
        case "Soybean": return "bg-blue-100 text-blue-800";
        case "Sugarcane": return "bg-green-100 text-green-800";
        case "Pigeonpea (Tur)": return "bg-yellow-100 text-yellow-800";
        case "Maize": return "bg-orange-100 text-orange-800";
        default: return "bg-gray-100 text-gray-800";
    }
}

// Render multi-line Chart.js for NDVI, NDWI and Soil Moisture
function renderTrendsChart(data) {
    const ctx = document.getElementById("trends-chart").getContext("2d");

    // Extract values
    const labels = data.map(row => {
        // Shorten label, e.g. "2025-07" to "Jul '25"
        const parts = row.month.split("-");
        const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
        const monthIdx = parseInt(parts[1]) - 1;
        const yearShort = parts[0].substring(2);
        return `${monthNames[monthIdx]} '${yearShort}`;
    });
    
    const ndviVals = data.map(row => row.ndvi);
    const ndwiVals = data.map(row => row.ndwi);
    const smVals = data.map(row => row.soil_moisture);

    // Destroy existing chart instance to prevent canvas bugs
    if (trendsChart) {
        trendsChart.destroy();
    }

    trendsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'NDVI (Greenness)',
                    data: ndviVals,
                    borderColor: '#10b981', // emerald-500
                    backgroundColor: 'transparent',
                    borderWidth: 2.5,
                    tension: 0.3,
                    pointRadius: 3
                },
                {
                    label: 'NDWI (Water Index)',
                    data: ndwiVals,
                    borderColor: '#3b82f6', // blue-500
                    backgroundColor: 'transparent',
                    borderWidth: 2,
                    tension: 0.3,
                    pointRadius: 3
                },
                {
                    label: 'Soil Moisture (Volumetric)',
                    data: smVals,
                    borderColor: '#f59e0b', // amber-500
                    backgroundColor: 'transparent',
                    borderWidth: 2,
                    borderDash: [4, 4],
                    tension: 0.3,
                    pointRadius: 3
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false // Using custom legend in HTML
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                y: {
                    min: -0.3,
                    max: 1.0,
                    ticks: {
                        stepSize: 0.2
                    },
                    grid: {
                        color: 'rgba(0, 0, 0, 0.05)'
                    }
                },
                x: {
                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

// Add event listener to Run Advisory button
function initAdvisoryButton() {
    const btn = document.getElementById("run-advisory-btn");
    btn.addEventListener("click", () => {
        if (!selectedFarmId) {
            alert("Please select a farm first.");
            return;
        }

        const month = document.getElementById("param-month").value;
        const soilMoisture = document.getElementById("param-soil-moisture").value;
        const temperature = document.getElementById("param-temperature").value;
        const rainForecasted = document.getElementById("param-rain").checked ? 1 : 0;

        // Visual feedback
        btn.disabled = true;
        btn.innerHTML = `
            <svg class="animate-spin h-5 w-5 mr-3 text-white" viewBox="0 0 24 24" fill="none">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <span>Running Inference...</span>
        `;

        const url = `/api/advisory/${selectedFarmId}?month=${month}&soil_moisture=${soilMoisture}&temperature=${temperature}&rain_forecasted=${rainForecasted}`;

        fetch(url)
            .then(res => {
                if (!res.ok) {
                    return res.json().then(json => { throw new Error(json.error || "Model error"); });
                }
                return res.json();
            })
            .then(data => {
                displayAdvisoryResults(data, soilMoisture, temperature, rainForecasted);
            })
            .catch(err => {
                console.error("Advisory error:", err);
                alert("Error running ML advisory: " + err.message + ". Make sure models are trained by running scripts/train_ml_models.py.");
            })
            .finally(() => {
                btn.disabled = false;
                btn.innerHTML = `
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
                    </svg>
                    <span>Apply Parameters & Run Advisory</span>
                `;
            });
    });
}

// Display recommendation in result card
function displayAdvisoryResults(data, sm, temp, rain) {
    const panel = document.getElementById("advisory-result-panel");
    panel.classList.remove("hidden");
    
    // Smooth scroll down to results panel if mobile
    panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

    const badge = document.getElementById("advisory-badge");
    const card = document.getElementById("advisory-card");
    const cropText = document.getElementById("advisory-crop");
    const stageText = document.getElementById("advisory-stage");
    const explanationText = document.getElementById("advisory-explanation");
    const probContainer = document.getElementById("probability-container");

    const advisory = data.irrigation_advisory;
    
    // Set crop details
    cropText.textContent = data.crop_type;
    stageText.textContent = data.growth_stage;

    // Apply color styling based on advisory recommendation
    if (advisory === "Irrigate Now") {
        badge.textContent = "Irrigate Now";
        badge.className = "px-3 py-1 text-xs font-bold uppercase rounded bg-red-100 text-red-800 border border-red-200";
        card.textContent = "🚨 CRITICAL: IRRIGATE NOW";
        card.className = "p-4 rounded border text-center font-bold text-lg bg-red-50 text-red-700 border-red-300";
    } else if (advisory === "Postpone Irrigation") {
        badge.textContent = "Postpone";
        badge.className = "px-3 py-1 text-xs font-bold uppercase rounded bg-yellow-100 text-yellow-800 border border-yellow-200";
        card.textContent = "⚠️ POSTPONE IRRIGATION";
        card.className = "p-4 rounded border text-center font-bold text-lg bg-yellow-50 text-yellow-700 border-yellow-300";
    } else { // No Action Needed
        badge.textContent = "No Action";
        badge.className = "px-3 py-1 text-xs font-bold uppercase rounded bg-green-100 text-green-800 border border-green-200";
        card.textContent = "✅ NO ACTION NEEDED";
        card.className = "p-4 rounded border text-center font-bold text-lg bg-green-50 text-green-700 border-green-300";
    }

    // Build agronomic dynamic explanation message
    let explanation = "";
    const smPct = (parseFloat(sm) * 100).toFixed(0);
    
    if (advisory === "Irrigate Now") {
        explanation = `The model has identified critical water stress. Under a temperature of ${temp}°C and with very low volumetric soil moisture (${smPct}%), the '${data.growth_stage}' growth stage of ${data.crop_type} is vulnerable to damage. Since there is no rain forecasted, immediate irrigation is advised to secure crop yield.`;
    } else if (advisory === "Postpone Irrigation") {
        explanation = `Although soil moisture is relatively low (${smPct}%), a significant rainfall event is forecasted in the near term. The model recommends postponing irrigation to conserve resources, avoid unnecessary expense, and minimize the risk of soil saturation/waterlogging when rain arrives.`;
    } else { // No Action Needed
        if (data.growth_stage === "Fallow") {
            explanation = `No active crops are in key vegetative/flowering stages on this farm. Soil is currently classified as 'Fallow'. Irrigation is not required at this stage.`;
        } else if (data.growth_stage === "Harvest") {
            explanation = `The crop '${data.crop_type}' is in its harvest stage. Moisture demand is very low, and dry conditions are preferred. Irrigation is unnecessary and could interfere with harvesting operations.`;
        } else {
            explanation = `Conditions are stable. Current soil moisture (${smPct}%) and the remote sensing crop water index are sufficient for the '${data.growth_stage}' phase of ${data.crop_type}. Water stress index is low, so no action is required.`;
        }
    }
    explanationText.textContent = explanation;

    // Build crop type classification confidence progress bars
    probContainer.innerHTML = "";
    if (data.crop_type_probabilities) {
        // Sort crop types by probability descending
        const sortedProbs = Object.entries(data.crop_type_probabilities)
            .sort((a, b) => b[1] - a[1]);

        sortedProbs.forEach(([cropName, prob]) => {
            const probPct = (prob * 100).toFixed(1);
            const isPredicted = cropName === data.crop_type;
            
            const rowHtml = `
                <div class="space-y-1">
                    <div class="flex justify-between text-[11px] text-gray-600">
                        <span class="${isPredicted ? 'font-bold text-green-700' : ''}">${cropName} ${isPredicted ? '✓' : ''}</span>
                        <span class="font-semibold">${probPct}%</span>
                    </div>
                    <div class="w-full bg-gray-200 rounded-full h-1.5">
                        <div class="h-1.5 rounded-full ${isPredicted ? 'bg-green-600' : 'bg-gray-400'}" style="width: ${probPct}%"></div>
                    </div>
                </div>
            `;
            probContainer.insertAdjacentHTML('beforeend', rowHtml);
        });
    }
}
