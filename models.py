from datetime import datetime
from pymongo import IndexModel, ASCENDING, DESCENDING
from bson import ObjectId


class FlightTracker:
    def __init__(self, db):
        self.db = db
        self.setup_collections()

    def setup_collections(self):
        # Active flights collection
        self.active_flights = self.db.active_flights
        self.flight_logs = self.db.flight_logs
        self.aircrafts = self.db.aircrafts
        self.airports = self.db.airports

        # Indexes for better performance
        self.active_flights.create_indexes([
            IndexModel([('flight_number', ASCENDING)]),
            IndexModel([('timestamp', DESCENDING)]),
            IndexModel([('icao_hex', ASCENDING)]),
            IndexModel([('status', ASCENDING)])
        ])

        self.flight_logs.create_indexes([
            IndexModel([('flight_number', ASCENDING)]),
            IndexModel([('departure_time', DESCENDING)]),
            IndexModel([('arrival_time', DESCENDING)]),
            IndexModel([('aircraft_id', ASCENDING)])
        ])

        self.aircrafts.create_index([('icao_hex', ASCENDING)], unique=True)
        self.airports.create_index([('icao_code', ASCENDING)], unique=True)



SCHEMA_DOCS = {
    "active_flights": {
        "description": "Real-time flight tracking data",
        "fields": {
            "_id": "ObjectId",
            "flight_number": "string (e.g., 'UA123')",
            "icao_hex": "string (unique aircraft identifier)",
            "latitude": "float",
            "longitude": "float",
            "altitude": "float (feet)",
            "speed": "float (knots)",
            "heading": "float (degrees 0-359)",
            "vertical_rate": "float (feet/minute)",
            "squawk_code": "string",
            "timestamp": "datetime",
            "last_updated": "datetime",
            "status": "string (active, completed, cancelled)",
            "departure_airport": "string (ICAO code)",
            "arrival_airport": "string (ICAO code)"
        }
    },
    "flight_logs": {
        "description": "Completed flight historical data",
        "fields": {
            "_id": "ObjectId",
            "flight_number": "string",
            "icao_hex": "string",
            "aircraft_id": "ObjectId",
            "tracking_data": "array of position updates",
            "departure_airport": "string",
            "arrival_airport": "string",
            "departure_time": "datetime",
            "arrival_time": "datetime",
            "duration_minutes": "float",
            "distance_km": "float",
            "max_altitude": "float",
            "avg_speed": "float",
            "created_at": "datetime"
        }
    },
    "aircrafts": {
        "description": "Aircraft metadata",
        "fields": {
            "_id": "ObjectId",
            "icao_hex": "string (unique)",
            "registration": "string",
            "aircraft_type": "string",
            "airline": "string",
            "model": "string"
        }
    },
    "airports": {
        "description": "Airport information",
        "fields": {
            "_id": "ObjectId",
            "icao_code": "string (unique)",
            "iata_code": "string",
            "name": "string",
            "city": "string",
            "country": "string",
            "latitude": "float",
            "longitude": "float"
        }
    }
}