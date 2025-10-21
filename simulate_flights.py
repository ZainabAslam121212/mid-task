from datetime import datetime, timezone
import time
import math
from database import db_instance
from models import FlightTracker


tracker = FlightTracker(db_instance.db)


def calculate_distance(lat1, lon1, lat2, lon2):
    """Haversine distance calculation"""
    R = 6371  # Earth radius in km
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def simulate_flight_movement(flight):
    """Simulate flight movement"""
    if 'arrival_airport' not in flight:
        print(f" No arrival airport for {flight.get('flight_number', 'Unknown')}")
        return

    # Get destination coordinates
    airport = tracker.airports.find_one({
        "$or": [
            {"icao_code": flight['arrival_airport'].upper()},
            {"iata_code": flight['arrival_airport'].upper()}
        ]
    })

    if not airport:
        print(f" Airport not found: {flight['arrival_airport']}")
        return

    dest_lat, dest_lon = airport['latitude'], airport['longitude']
    current_lat, current_lon = flight['latitude'], flight['longitude']

    print(f" {flight.get('flight_number')}: {flight.get('departure_airport', 'Unknown')} → {flight['arrival_airport']}")

    # Move towards destination
    max_iterations = 20
    for iteration in range(max_iterations):
        # Calculate direction and move
        lat_diff = dest_lat - current_lat
        lon_diff = dest_lon - current_lon
        current_lat += lat_diff * 0.3
        current_lon += lon_diff * 0.3

        # Calculate distance and adjust altitude
        distance = calculate_distance(current_lat, current_lon, dest_lat, dest_lon)

        if distance > 500:
            altitude = 35000
            speed = 450
        elif distance > 200:
            altitude = 25000
            speed = 350
        elif distance > 100:
            altitude = 15000
            speed = 250
        elif distance > 50:
            altitude = 10000
            speed = 200
        elif distance > 20:
            altitude = 5000
            speed = 150
        else:
            altitude = 2000
            speed = 120

        tracking_point = {
            "icao_hex": flight['icao_hex'],
            "flight_number": flight.get('flight_number'),
            "latitude": current_lat,
            "longitude": current_lon,
            "altitude": altitude,
            "speed": speed,
            "heading": flight.get('heading', 0),
            "vertical_rate": 0,
            "squawk_code": flight.get('squawk_code', ''),
            "timestamp": datetime.now(timezone.utc),
            "last_updated": datetime.now(timezone.utc),
            "departure_airport": flight.get('departure_airport'),
            "arrival_airport": flight.get('arrival_airport'),
            "status": "active"
        }

        # Insert NEW record
        tracker.active_flights.insert_one(tracking_point)

        print(f" {flight.get('flight_number')} - {distance:.1f}km to go, Alt: {altitude:.0f}ft")

        # Check if reached destination
        if distance < 50 or (altitude < 10000 and speed < 200):
            print(f" Flight {flight.get('flight_number')} reached destination")
            print(f"   Waiting for automatic archiving...")
            break

        time.sleep(3)

    print(f" Simulation completed for {flight.get('flight_number')}")


def main():
    print("Starting flight simulation ...")

    while True:
        active_flights = list(tracker.active_flights.find({"status": "active"}))
        flights_with_destinations = [f for f in active_flights if 'arrival_airport' in f]

        if not flights_with_destinations:
            print(" No active flights with destinations. Waiting for new flights...")
            time.sleep(10)
            continue

        print(f" Simulating {len(flights_with_destinations)} active flights")

        for flight in flights_with_destinations:
            simulate_flight_movement(flight)

        # Check progress
        completed_count = tracker.flight_logs.count_documents({})
        active_count = tracker.active_flights.count_documents({"status": "active"})
        print(f"\n Progress: {completed_count} completed, {active_count} active")
        print(" Background task will automatically archive completed flights every 30 seconds")
        time.sleep(5)


if __name__ == "__main__":
    main()