from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import os
from datetime import datetime


class MongoDB:
    def __init__(self):
        self.client = None
        self.db = None
        self.connect()

    def connect(self):
        try:
            # Connect to MongoDB
            mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
            self.client = MongoClient(mongodb_uri)
            self.db = self.client.flight_tracker

            # Test connection
            self.client.admin.command('ping')
            print("Successfully connected to MongoDB")

        except ConnectionFailure as e:
            print(f"Could not connect to MongoDB: {e}")
            raise

    def close_connection(self):
        if self.client:
            self.client.close()

    def get_database_stats(self):
        """Get database statistics for monitoring"""
        try:
            db_stats = self.db.command("dbstats")
            collections = self.db.list_collection_names()

            stats = {
                "database": "flight_tracker",
                "collections": collections,
                "total_size": db_stats.get('dataSize', 0),
                "objects": db_stats.get('objects', 0),
                "collections_count": db_stats.get('collections', 0)
            }

            # Get collection counts
            for collection in collections:
                stats[f"{collection}_count"] = self.db[collection].count_documents({})

            return stats
        except Exception as e:
            return {"error": str(e)}


# Create database instance
db_instance = MongoDB()