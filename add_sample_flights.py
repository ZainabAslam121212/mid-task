from database import db_instance
from models import FlightTracker
from datetime import datetime, timezone
import time

tracker = FlightTracker(db_instance.db)


def add_sample_flights_with_airports():

    sample_flights = [
        {
            "icao_hex": "d4e5f6",
            "flight_number": "AA456",
            "latitude": 40.6397,
            "longitude": -73.7789,
            "altitude": 35000,
            "speed": 450,
            "heading": 270,
            "vertical_rate": 0,
            "squawk_code": "1234",
            "departure_airport": "KJFK",
            "arrival_airport": "KLAX",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        },
        {
            "icao_hex": "g7h8i9",
            "flight_number": "DL789",
            "latitude": 33.9425,
            "longitude": -118.4081,
            "altitude": 35000,
            "speed": 450,
            "heading": 90,
            "vertical_rate": 0,
            "squawk_code": "5678",
            "departure_airport": "KLAX",
            "arrival_airport": "KJFK",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        },
        {
            "icao_hex": "j1k2l3",
            "flight_number": "WN345",
            "latitude": 41.9786,
            "longitude": -87.9047,
            "altitude": 35000,
            "speed": 450,
            "heading": 270,
            "vertical_rate": 0,
            "squawk_code": "2468",
            "departure_airport": "KORD",
            "arrival_airport": "KLAX",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        },
        {
            "icao_hex": "m4n5o6",
            "flight_number": "UA123",
            "latitude": 40.6397,
            "longitude": -73.7789,
            "altitude": 35000,
            "speed": 450,
            "heading": 45,
            "vertical_rate": 0,
            "squawk_code": "1357",
            "departure_airport": "KJFK",
            "arrival_airport": "EGLL",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        },
        {
            "icao_hex": "p7q8r9",
            "flight_number": "BA789",
            "latitude": 51.4700,
            "longitude": -0.4543,
            "altitude": 35000,
            "speed": 450,
            "heading": 225,
            "vertical_rate": 0,
            "squawk_code": "2468",
            "departure_airport": "EGLL",
            "arrival_airport": "KJFK",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        },
        {
            "icao_hex": "s1t2u3",
            "flight_number": "EK202",
            "latitude": 25.2532,
            "longitude": 55.3657,
            "altitude": 35000,
            "speed": 450,
            "heading": 90,
            "vertical_rate": 0,
            "squawk_code": "3691",
            "departure_airport": "OMDB",
            "arrival_airport": "RJTT",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        },
        {
            "icao_hex": "v4w5x6",
            "flight_number": "LH456",
            "latitude": 50.0379,
            "longitude": 8.5622,
            "altitude": 35000,
            "speed": 450,
            "heading": 315,
            "vertical_rate": 0,
            "squawk_code": "4826",
            "departure_airport": "EDDF",
            "arrival_airport": "KJFK",
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "status": "active"
        }
    ]



    result = tracker.active_flights.insert_many(sample_flights)

    print(f"Added {len(result.inserted_ids)} sample flights with arrival airports")
    print("Sample flights added:")
    for flight in sample_flights:
        print(f"   - {flight['flight_number']}: {flight['departure_airport']} → {flight['arrival_airport']}")


def test_archiving():
    """Test if flights get archived properly"""
    print("\n Testing archiving")

    # Wait a bit for background cleanup to run
    time.sleep(5)

    # Check active flights
    active_count = tracker.active_flights.count_documents({"status": "active"})
    print(f" Active flights: {active_count}")

    # Check flight logs
    logs_count = tracker.flight_logs.count_documents({})
    print(f" Flight logs: {logs_count}")

    if logs_count > 0:
        print("Archiving is working")
    else:
        print("No flights archived yet. Run simulate_flights.py to move flights to destination")


if __name__ == "__main__":
    add_sample_flights_with_airports()
    test_archiving()