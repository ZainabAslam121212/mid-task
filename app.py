from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime, timedelta
from bson import ObjectId, json_util
import json
import os
import math
import threading
import time
from database import db_instance
from models import FlightTracker, SCHEMA_DOCS

app = Flask(__name__)
CORS(app)

# Initialize flight tracker
tracker = FlightTracker(db_instance.db)


def json_response(data, status=200):
    """Convert MongoDB documents to JSON properly"""
    return app.response_class(
        response=json.dumps(data, default=json_util.default),
        status=status,
        mimetype='application/json'
    )


# Serve Frontend
@app.route('/')
def serve_frontend():
    """Serve the main frontend page"""
    frontend_path = os.path.join(os.path.dirname(__file__), '../frontend')
    return send_from_directory(frontend_path, 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    """Serve static files (CSS, JS, etc.)"""
    frontend_path = os.path.join(os.path.dirname(__file__), '../frontend')
    return send_from_directory(frontend_path, path)


# POST API - Ingest flight data
@app.route('/api/flight/data', methods=['POST'])
def ingest_flight_data():
    """
    POST API to ingest flight tracking data from receivers

    Expected JSON payload:
    {
        "icao_hex": "a1b2c3",          # Required: Unique aircraft identifier
        "flight_number": "UA123",      # Optional: Flight number
        "latitude": 40.7128,           # Required: Current latitude
        "longitude": -74.0060,         # Required: Current longitude
        "altitude": 35000,             # Optional: Altitude in feet
        "speed": 450,                  # Optional: Speed in knots
        "heading": 180,                # Optional: Heading in degrees
        "vertical_rate": 0,            # Optional: Vertical rate ft/min
        "squawk_code": "1234",         # Optional: Squawk code
        "timestamp": "2024-01-15T10:30:00Z"  # Optional: Defaults to now
    }
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['icao_hex', 'latitude', 'longitude']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    "error": f"Missing required field: {field}",
                    "required_fields": required_fields
                }), 400

        # Enhanced data validation
        validation_errors = validate_flight_data(data)
        if validation_errors:
            return jsonify({
                "error": "Data validation failed",
                "details": validation_errors
            }), 400

        # Prepare document for insertion
        timestamp = datetime.fromisoformat(
            data['timestamp'].replace('Z', '+00:00')) if 'timestamp' in data else datetime.utcnow()

        flight_data = {
            "icao_hex": data['icao_hex'],
            "flight_number": data.get('flight_number', 'UNKNOWN'),
            "latitude": float(data['latitude']),
            "longitude": float(data['longitude']),
            "altitude": float(data.get('altitude', 0)),
            "speed": float(data.get('speed', 0)),
            "heading": float(data.get('heading', 0)),
            "vertical_rate": float(data.get('vertical_rate', 0)),
            "squawk_code": data.get('squawk_code', ''),
            "timestamp": timestamp,
            "last_updated": datetime.utcnow(),
            "status": "active"
        }

        # Add departure/arrival airports if available
        if 'departure_airport' in data:
            flight_data['departure_airport'] = data['departure_airport']
        if 'arrival_airport' in data:
            flight_data['arrival_airport'] = data['arrival_airport']

        # Insert into active flights
        result = tracker.active_flights.insert_one(flight_data)

        # Check if flight should be moved to logs
        if 'arrival_airport' in data:
            should_archive = should_archive_flight(flight_data, data['arrival_airport'])
            if should_archive:
                query = {"icao_hex": data['icao_hex']}
                archive_result = archive_flight_to_logs(query)
                if archive_result:
                    return jsonify({
                        "message": "Flight data ingested and flight archived (reached destination)",
                        "id": str(result.inserted_id),
                        "timestamp": flight_data['timestamp'].isoformat(),
                        "status": "completed"
                    }), 201

        return jsonify({
            "message": "Flight data ingested successfully",
            "id": str(result.inserted_id),
            "timestamp": flight_data['timestamp'].isoformat()
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# GET API - Track flight
@app.route('/api/flight/track', methods=['GET'])
def track_flight():
    """
    GET API to track flight location at given time

    Query Parameters:
    - flight_number (optional): Flight number (e.g., UA123)
    - icao_hex (optional): Aircraft ICAO hex code
    - timestamp (optional): Specific timestamp (ISO format)
    - range_start, range_end (optional): Time range for tracking history

    Returns:
    {
        "flight_info": { ... },
        "current_position": { ... },
        "tracking_history": [ ... ],
        "flight_path": [ ... ]
    }
    """
    try:
        flight_number = request.args.get('flight_number')
        icao_hex = request.args.get('icao_hex')
        timestamp = request.args.get('timestamp')
        range_start = request.args.get('range_start')
        range_end = request.args.get('range_end')

        if not flight_number and not icao_hex:
            return jsonify({
                "error": "Either flight_number or icao_hex must be provided"
            }), 400

        # Build query
        query = {}
        if flight_number:
            query['flight_number'] = flight_number.upper()
        if icao_hex:
            query['icao_hex'] = icao_hex.lower()

        # Get current position (most recent)
        current_position = tracker.active_flights.find_one(
            query,
            sort=[('timestamp', -1)]
        )

        # Get tracking history based on time range
        history_query = query.copy()
        if range_start and range_end:
            history_query['timestamp'] = {
                '$gte': datetime.fromisoformat(range_start.replace('Z', '+00:00')),
                '$lte': datetime.fromisoformat(range_end.replace('Z', '+00:00'))
            }
        elif timestamp:
            specific_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            # Get position at specific time
            history_query['timestamp'] = {
                '$gte': specific_time - timedelta(minutes=5),
                '$lte': specific_time + timedelta(minutes=5)
            }

        tracking_history = list(tracker.active_flights.find(
            history_query,
            sort=[('timestamp', 1)]
        ).limit(100))  # Limit to prevent huge responses

        # Get completed flight logs if available
        completed_flight = tracker.flight_logs.find_one(query)

        # Prepare response
        response = {
            "flight_info": get_flight_info(query),
            "current_position": convert_to_json(current_position) if current_position else None,
            "tracking_history": convert_to_json(tracking_history),
            "completed_flight_data": convert_to_json(completed_flight) if completed_flight else None
        }

        return json_response(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500




@app.route('/api/flights/completed', methods=['GET'])
def get_completed_flights():
    """Get all completed flights from logs"""
    try:
        completed_flights = list(tracker.flight_logs.find(
            {},
            sort=[('arrival_time', -1)]
        ).limit(100))

        return json_response({
            "count": len(completed_flights),
            "flights": convert_to_json(completed_flights)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500




@app.route('/api/system/stats', methods=['GET'])
def get_system_stats():
    """Get system statistics"""
    try:
        db_stats = db_instance.get_database_stats()

        # Flight statistics
        active_count = tracker.active_flights.count_documents({"status": "active"})
        completed_count = tracker.flight_logs.count_documents({})

        stats = {
            "database": db_stats,
            "flights": {
                "active": active_count,
                "completed": completed_count,
                "total_tracked": active_count + completed_count
            },
            "last_updated": datetime.utcnow().isoformat()
        }

        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Enhanced Helper functions
def convert_to_json(data):
    """Convert MongoDB documents to JSON serializable format"""
    if data is None:
        return None
    return json.loads(json_util.dumps(data))


def get_flight_info(query):
    """Get flight information from aircraft database"""
    aircraft = tracker.aircrafts.find_one({"icao_hex": query.get('icao_hex')})
    if aircraft:
        return {
            "flight_number": query.get('flight_number'),
            "icao_hex": query.get('icao_hex'),
            "aircraft_type": aircraft.get('aircraft_type'),
            "airline": aircraft.get('airline'),
            "registration": aircraft.get('registration')
        }
    return {"flight_number": query.get('flight_number'), "icao_hex": query.get('icao_hex')}


def validate_flight_data(data):
    """Enhanced validation for flight data"""
    errors = []

    if not (-90 <= float(data['latitude']) <= 90):
        errors.append("Latitude must be between -90 and 90")

    if not (-180 <= float(data['longitude']) <= 180):
        errors.append("Longitude must be between -180 and 180")

    if 'altitude' in data and float(data['altitude']) < 0:
        errors.append("Altitude cannot be negative")

    if 'speed' in data and float(data['speed']) < 0:
        errors.append("Speed cannot be negative")

    if 'heading' in data and not (0 <= float(data['heading']) <= 360):
        errors.append("Heading must be between 0 and 360 degrees")

    return errors if errors else None


def get_airport_coordinates(airport_code):
    """Get airport coordinates from database"""
    airport = tracker.airports.find_one({
        "$or": [
            {"icao_code": airport_code.upper()},
            {"iata_code": airport_code.upper()}
        ]
    })

    if airport:
        return (airport['latitude'], airport['longitude'])
    return None


def calculate_distance(point1, point2):
    """
    Calculate distance between two points using Haversine formula
    Returns distance in kilometers
    """
    lat1, lon1 = point1
    lat2, lon2 = point2

    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    # Haversine formula
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    # Earth radius in kilometers
    radius = 6371.0

    return radius * c


def should_archive_flight(flight_data, arrival_airport):
    """Check if flight has reached destination"""
    arrival_pos = get_airport_coordinates(arrival_airport)

    if not arrival_pos:
        return False  # Can't determine without airport coordinates

    current_pos = (flight_data['latitude'], flight_data['longitude'])
    distance = calculate_distance(current_pos, arrival_pos)

    # Archive if within 50km OR at low altitude and slow speed
    within_arrival_zone = distance < 50
    low_and_slow = flight_data['altitude'] < 10000 and flight_data.get('speed', 0) < 200

    return within_arrival_zone or low_and_slow


def background_cleanup_task():
    """Background task to automatically archive completed flights"""
    while True:
        try:
            # Find active flights that should be archived
            active_flights = list(tracker.active_flights.find({"status": "active"}))
            archived_count = 0

            for flight in active_flights:
                if 'arrival_airport' in flight:
                    if should_archive_flight(flight, flight['arrival_airport']):
                        result = archive_flight_to_logs({"icao_hex": flight['icao_hex']})
                        if result:
                            archived_count += 1
                            print(f"AUTOMATIC ARCHIVE: {flight.get('flight_number', 'Unknown')}")

            if archived_count > 0:
                print(f" Auto-archived {archived_count} completed flights")

            time.sleep(30)  # Check every 30 seconds

        except Exception as e:
            print(f"Cleanup task error: {e}")
            time.sleep(60)


def archive_flight_to_logs(query):
    """Archive completed flight to logs collection"""
    try:
        # Get all tracking data for this flight
        tracking_data = list(tracker.active_flights.find(query, sort=[('timestamp', 1)]))

        if not tracking_data:
            print(f"No tracking data found for query: {query}")
            return None

        # Calculate flight statistics
        first_point = tracking_data[0]
        last_point = tracking_data[-1]

        # Calculate total distance
        total_distance = 0
        for i in range(1, len(tracking_data)):
            prev = tracking_data[i - 1]
            curr = tracking_data[i]
            total_distance += calculate_distance(
                (prev['latitude'], prev['longitude']),
                (curr['latitude'], curr['longitude'])
            )

        flight_log = {
            "flight_number": first_point.get('flight_number', 'UNKNOWN'),
            "icao_hex": first_point.get('icao_hex'),
            "tracking_data": tracking_data,
            "departure_airport": first_point.get('departure_airport'),
            "arrival_airport": last_point.get('arrival_airport'),
            "departure_time": first_point.get('timestamp'),
            "arrival_time": last_point.get('timestamp'),
            "duration_minutes": (last_point.get('timestamp') - first_point.get('timestamp')).total_seconds() / 60,
            "distance_km": total_distance,
            "max_altitude": max([point.get('altitude', 0) for point in tracking_data]),
            "avg_speed": sum([point.get('speed', 0) for point in tracking_data]) / len(tracking_data),
            "created_at": datetime.utcnow()
        }

        # Insert into logs
        result = tracker.flight_logs.insert_one(flight_log)

        # Remove from active flights
        delete_result = tracker.active_flights.delete_many(query)

        print(
            f" AUTOMATIC ARCHIVE: {first_point.get('flight_number', 'Unknown')} to logs. Deleted {delete_result.deleted_count} active records.")

        return result

    except Exception as e:
        print(f" Error archiving flight: {e}")
        return None


def start_background_tasks():
    """Start automatic archiving background task"""
    cleanup_thread = threading.Thread(target=background_cleanup_task, daemon=True)
    cleanup_thread.start()
    print("Automatic flight archiving ENABLED")


if __name__ == '__main__':
    start_background_tasks()
    print(" Flight Tracker API Started ")
    app.run(debug=True, host='0.0.0.0', port=5000)