from database import db_instance
from models import FlightTracker
import json


def initialize_sample_data():
    tracker = FlightTracker(db_instance.db)

    # Clear existing data to avoid duplicates
    tracker.aircrafts.delete_many({})
    tracker.airports.delete_many({})

    # Enhanced sample aircraft data
    aircrafts = [
        {
            "icao_hex": "a1b2c3",
            "registration": "N123UA",
            "aircraft_type": "Boeing 737-800",
            "airline": "United Airlines",
            "model": "B738"
        },
        {
            "icao_hex": "d4e5f6",
            "registration": "N456AA",
            "aircraft_type": "Airbus A320",
            "airline": "American Airlines",
            "model": "A320"
        },
        {
            "icao_hex": "g7h8i9",
            "registration": "N789DL",
            "aircraft_type": "Boeing 757-200",
            "airline": "Delta Air Lines",
            "model": "B752"
        },
        {
            "icao_hex": "j1k2l3",
            "registration": "N345SW",
            "aircraft_type": "Airbus A321",
            "airline": "Southwest Airlines",
            "model": "A321"
        },
        {
            "icao_hex": "m4n5o6",
            "registration": "N678EK",
            "aircraft_type": "Boeing 777-300ER",
            "airline": "Emirates",
            "model": "B77W"
        },
        {
            "icao_hex": "p7q8r9",
            "registration": "N901BA",
            "aircraft_type": "Airbus A380",
            "airline": "British Airways",
            "model": "A388"
        }
    ]

    airports = [
        {
            "icao_code": "KJFK",
            "iata_code": "JFK",
            "name": "John F Kennedy International Airport",
            "city": "New York",
            "country": "United States",
            "latitude": 40.639751,
            "longitude": -73.778925
        },
        {
            "icao_code": "KLAX",
            "iata_code": "LAX",
            "name": "Los Angeles International Airport",
            "city": "Los Angeles",
            "country": "United States",
            "latitude": 33.942536,
            "longitude": -118.408075
        },
        {
            "icao_code": "KORD",
            "iata_code": "ORD",
            "name": "Chicago O'Hare International Airport",
            "city": "Chicago",
            "country": "United States",
            "latitude": 41.978611,
            "longitude": -87.904724
        },
        {
            "icao_code": "EGLL",
            "iata_code": "LHR",
            "name": "Heathrow Airport",
            "city": "London",
            "country": "United Kingdom",
            "latitude": 51.470022,
            "longitude": -0.454295
        },
        {
            "icao_code": "LFPG",
            "iata_code": "CDG",
            "name": "Charles de Gaulle Airport",
            "city": "Paris",
            "country": "France",
            "latitude": 49.009722,
            "longitude": 2.547778
        },
        {
            "icao_code": "RJTT",
            "iata_code": "HND",
            "name": "Haneda Airport",
            "city": "Tokyo",
            "country": "Japan",
            "latitude": 35.552258,
            "longitude": 139.779694
        }
    ]

    # Insert data
    tracker.aircrafts.insert_many(aircrafts)
    tracker.airports.insert_many(airports)

    print(f"Sample data initialized successfully")
    print(f"Added {len(aircrafts)} aircraft from {len(airports)} airports")
    print("\nAircraft available for testing:")
    for aircraft in aircrafts:
        print(f"  - {aircraft['airline']}: {aircraft['aircraft_type']} ({aircraft['icao_hex']})")


if __name__ == "__main__":
    initialize_sample_data()