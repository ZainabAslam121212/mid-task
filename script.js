// Mapbox configuration
mapboxgl.accessToken = 'pk.eyJ1IjoiemFpbmFiMTIiLCJhIjoiY21nczRtcWEzMGp2azJqczhmcXRndnA4diJ9.qXpaaJEyQ6WJA0Q_3AQu3w'; // Replace with your token

// Initialize map
const map = new mapboxgl.Map({
    container: 'map',
    style: 'mapbox://styles/mapbox/streets-v12',
    center: [-74.006, 40.7128], // New York
    zoom: 2
});

let currentFlightSource = null;

// API base URL
const API_BASE = 'http://localhost:5000/api';

// Track flight function
async function trackFlight() {
    const flightNumber = document.getElementById('flightNumber').value;
    const icaoHex = document.getElementById('icaoHex').value;

    if (!flightNumber && !icaoHex) {
        alert('Please enter either Flight Number or ICAO Hex');
        return;
    }

    try {
        let url = `${API_BASE}/flight/track?`;
        if (flightNumber) url += `flight_number=${flightNumber}`;
        if (icaoHex) url += `&icao_hex=${icaoHex}`;

        const response = await fetch(url);
        const data = await response.json();

        displayFlightInfo(data);
        displayFlightOnMap(data);
        displayTrackingHistory(data.tracking_history);

    } catch (error) {
        console.error('Error tracking flight:', error);
        alert('Error tracking flight. Please check console for details.');
    }
}

// Display flight information
function displayFlightInfo(data) {
    const flightInfoDiv = document.getElementById('flightInfo');

    if (!data.current_position) {
        flightInfoDiv.innerHTML = '<div class="flight-data">No flight data found</div>';
        return;
    }

    const pos = data.current_position;

    // FIX: Handle date parsing safely
    let displayDate;
    try {
        const timestamp = new Date(pos.timestamp);
        displayDate = isNaN(timestamp.getTime()) ? 'Recent' : timestamp.toLocaleString();
    } catch (error) {
        displayDate = 'Recent';
    }

    flightInfoDiv.innerHTML = `
        <h3>Flight Information</h3>
        <div class="flight-data">
            <strong>Flight:</strong> ${data.flight_info.flight_number || 'N/A'}<br>
            <strong>Aircraft:</strong> ${data.flight_info.aircraft_type || 'N/A'}<br>
            <strong>Airline:</strong> ${data.flight_info.airline || 'N/A'}<br>
            <strong>Position:</strong> ${pos.latitude.toFixed(4)}, ${pos.longitude.toFixed(4)}<br>
            <strong>Altitude:</strong> ${pos.altitude} ft<br>
            <strong>Speed:</strong> ${pos.speed} knots<br>
            <strong>Heading:</strong> ${pos.heading}°<br>
            <strong>Last Update:</strong> ${displayDate}
        </div>
    `;
}

// Display flight on map
function displayFlightOnMap(data) {
    if (!data.tracking_history || data.tracking_history.length === 0) return;

    // Remove existing flight source
    if (currentFlightSource) {
        if (map.getSource(currentFlightSource)) {
            map.removeLayer(currentFlightSource + '-line');
            map.removeLayer(currentFlightSource + '-point');
            map.removeSource(currentFlightSource);
        }
    }

    const flightId = data.flight_info.icao_hex || data.flight_info.flight_number;
    currentFlightSource = `flight-${flightId}`;

    // Prepare coordinates for the flight path
    const coordinates = data.tracking_history.map(point => [point.longitude, point.latitude]);
    const currentPos = coordinates[coordinates.length - 1];

    // Add flight path source
    map.addSource(currentFlightSource, {
        type: 'geojson',
        data: {
            type: 'Feature',
            properties: {},
            geometry: {
                type: 'LineString',
                coordinates: coordinates
            }
        }
    });

    // Add flight path layer
    map.addLayer({
        id: currentFlightSource + '-line',
        type: 'line',
        source: currentFlightSource,
        layout: {
            'line-join': 'round',
            'line-cap': 'round'
        },
        paint: {
            'line-color': '#3498db',
            'line-width': 3,
            'line-opacity': 0.7
        }
    });

    // Add current position marker
    map.addSource(currentFlightSource + '-point', {
        type: 'geojson',
        data: {
            type: 'Feature',
            geometry: {
                type: 'Point',
                coordinates: currentPos
            },
            properties: {
                title: data.flight_info.flight_number || 'Flight'
            }
        }
    });

    map.addLayer({
        id: currentFlightSource + '-point',
        type: 'circle',
        source: currentFlightSource + '-point',
        paint: {
            'circle-radius': 8,
            'circle-color': '#e74c3c',
            'circle-stroke-width': 2,
            'circle-stroke-color': '#ffffff'
        }
    });

    // Fit map to show entire flight path
    const bounds = coordinates.reduce((bounds, coord) => {
        return bounds.extend(coord);
    }, new mapboxgl.LngLatBounds(coordinates[0], coordinates[0]));

    map.fitBounds(bounds, {
        padding: 50,
        duration: 1000
    });
}

// Display tracking history
function displayTrackingHistory(history) {
    const historyDiv = document.getElementById('trackingHistory');

    if (!history || history.length === 0) {
        historyDiv.innerHTML = '<h3>Tracking History</h3><p>No history available</p>';
        return;
    }

    let historyHTML = '<h3>Tracking History</h3>';
    history.slice(-10).forEach(point => {
        // FIX: Handle date parsing safely
        let displayTime;
        try {
            const timestamp = new Date(point.timestamp);
            displayTime = isNaN(timestamp.getTime()) ? 'Recent' : timestamp.toLocaleString();
        } catch (error) {
            displayTime = 'Recent';
        }

        historyHTML += `
            <div class="history-item">
                <strong>${displayTime}</strong><br>
                Pos: ${point.latitude.toFixed(4)}, ${point.longitude.toFixed(4)}<br>
                Alt: ${point.altitude}ft | Spd: ${point.speed}kts | Hdg: ${point.heading}°
            </div>
        `;
    });

    historyDiv.innerHTML = historyHTML;
}

// Show active flights
async function showActiveFlights() {
    try {
        const response = await fetch(`${API_BASE}/flights/active`);
        const data = await response.json();

        const apiResults = document.getElementById('apiResults');
        apiResults.innerHTML = `<h4>Active Flights (${data.count})</h4><pre>${JSON.stringify(data, null, 2)}</pre>`;

    } catch (error) {
        console.error('Error fetching active flights:', error);
    }
}

// Show data ingestion form
function showDataIngestionForm() {
    const apiResults = document.getElementById('apiResults');
    apiResults.innerHTML = `
        <h4>Test Data Ingestion</h4>
        <div class="data-form">
            <div class="form-group">
                <label>ICAO Hex:</label>
                <input type="text" id="ingestIcao" value="a1b2c3">
            </div>
            <div class="form-group">
                <label>Flight Number:</label>
                <input type="text" id="ingestFlight" value="TEST123">
            </div>
            <div class="form-group">
                <label>Latitude:</label>
                <input type="number" id="ingestLat" value="40.7128" step="0.0001">
            </div>
            <div class="form-group">
                <label>Longitude:</label>
                <input type="number" id="ingestLon" value="-74.0060" step="0.0001">
            </div>
            <div class="form-group">
                <label>Altitude (ft):</label>
                <input type="number" id="ingestAlt" value="35000">
            </div>
            <div class="form-group">
                <label>Speed (knots):</label>
                <input type="number" id="ingestSpeed" value="450">
            </div>
            <button onclick="ingestTestData()">Send Data</button>
        </div>
    `;
}

// Ingest test data
async function ingestTestData() {
    const data = {
        icao_hex: document.getElementById('ingestIcao').value,
        flight_number: document.getElementById('ingestFlight').value,
        latitude: parseFloat(document.getElementById('ingestLat').value),
        longitude: parseFloat(document.getElementById('ingestLon').value),
        altitude: parseFloat(document.getElementById('ingestAlt').value),
        speed: parseFloat(document.getElementById('ingestSpeed').value),
        heading: Math.floor(Math.random() * 360),
        vertical_rate: 0,
        squawk_code: '1234',
        timestamp: new Date().toISOString()
    };

    try {
        const response = await fetch(`${API_BASE}/flight/data`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });

        const result = await response.json();
        const apiResults = document.getElementById('apiResults');
        apiResults.innerHTML += `<pre>Response: ${JSON.stringify(result, null, 2)}</pre>`;

    } catch (error) {
        console.error('Error ingesting data:', error);
    }
}

// Show system statistics
async function showSystemStats() {
    try {
        const response = await fetch(`${API_BASE}/system/stats`);
        const data = await response.json();

        const apiResults = document.getElementById('apiResults');
        apiResults.innerHTML = `<h4>System Statistics</h4><pre>${JSON.stringify(data, null, 2)}</pre>`;

    } catch (error) {
        console.error('Error fetching system stats:', error);
    }
}

// Initialize map when loaded
map.on('load', () => {
    console.log('Map loaded successfully');
});

// Enhanced form handling for flight data ingestion
document.addEventListener('DOMContentLoaded', function() {
    console.log('Enhanced flight tracking loaded');

    // Look for any form that might be used for flight tracking
    const forms = document.querySelectorAll('form');

    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            console.log('Form submitted - creating new flight');

            // Try to find flight number and ICAO hex inputs
            const flightInput = form.querySelector('input[placeholder*="flight" i], input[name*="flight" i], #flight-number, #flightNumber');
            const icaoInput = form.querySelector('input[placeholder*="icao" i], input[name*="icao" i], #icao-hex, #icaoHex');

            const flightNumber = flightInput ? flightInput.value : 'FL' + Math.random().toString(36).substr(2, 4).toUpperCase();
            const icaoHex = icaoInput ? icaoInput.value : Math.random().toString(36).substr(2, 6).toLowerCase();

            // Create flight data
            const flightData = {
                icao_hex: icaoHex,
                flight_number: flightNumber,
                latitude: 40.7128 + (Math.random() - 0.5) * 2,
                longitude: -74.006 + (Math.random() - 0.5) * 2,
                altitude: 30000 + Math.random() * 10000,
                speed: 400 + Math.random() * 200,
                heading: Math.random() * 360,
                vertical_rate: 0,
                squawk_code: Math.floor(1000 + Math.random() * 9000).toString(),
                timestamp: new Date().toISOString()
            };

            console.log('Sending flight data:', flightData);

            // Send to backend API
            fetch('/api/flight/data', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(flightData)
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                console.log('Flight added to MongoDB:', data);
                alert(`Flight ${flightNumber} added successfully!\nCheck MongoDB for the new flight.`);

                // Clear form inputs
                if (flightInput) flightInput.value = '';
                if (icaoInput) icaoInput.value = '';
            })
            .catch(error => {
                console.error('Error adding flight:', error);
                alert(` Error adding flight: ${error.message}`);
            });
        });
    });

    // Add quick test buttons for debugging
    addDebugButtons();
});

// Add debug buttons to test functionality
function addDebugButtons() {
    const debugHTML = `
        <div style="position: fixed; top: 10px; right: 10px; background: white; padding: 10px; border: 1px solid #ccc; z-index: 1000;">
            <strong>Debug Tools</strong><br>
            <button onclick="testAddFlight()">Test Add Flight</button>
            <button onclick="checkActiveFlights()">Check Active Flights</button>
            <button onclick="clearAllFlights()">Clear All Flights</button>
        </div>
    `;

    document.body.insertAdjacentHTML('beforeend', debugHTML);
}

// Test function to add a flight
async function testAddFlight() {
    const testFlight = {
        icao_hex: 'test' + Math.random().toString(36).substr(2, 4),
        flight_number: 'TEST' + Math.floor(Math.random() * 1000),
        latitude: 40.7128 + (Math.random() - 0.5) * 5,
        longitude: -74.006 + (Math.random() - 0.5) * 5,
        altitude: 35000,
        speed: 450,
        heading: Math.random() * 360,
        vertical_rate: 0,
        squawk_code: '1234',
        timestamp: new Date().toISOString()
    };

    try {
        const response = await fetch('/api/flight/data', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(testFlight)
        });

        const result = await response.json();
        alert(`Test flight added!\nFlight: ${testFlight.flight_number}\nCheck MongoDB!`);
        console.log('Test flight result:', result);
    } catch (error) {
        alert(` Error: ${error.message}`);
    }
}

// Check active flights
async function checkActiveFlights() {
    try {
        const response = await fetch('/api/flights/active');
        const data = await response.json();
        alert(`Active flights: ${data.count}\nCheck console for details`);
        console.log('Active flights:', data);
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
}

// Clear all flights (use with caution)
async function clearAllFlights() {
    if (confirm('Delete all flights from MongoDB?')) {
        // Note: This would require a DELETE endpoint in your backend
        alert('This feature requires a DELETE endpoint in your backend');
    }
}