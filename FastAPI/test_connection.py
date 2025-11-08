from dotenv import load_dotenv
import os
from pymongo import MongoClient

# Load environment variables
load_dotenv()
mongodb_uri = os.getenv('MONGODB_URI', 'Not found')
db_name = os.getenv('MONGODB_DB_NAME', 'Not found')

print(f"MongoDB URI: {mongodb_uri}")
print(f"Database Name: {db_name}")

# Test connection
try:
    client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    db = client[db_name]

    # Test creating a document
    test_collection = db['test_connection']
    test_doc = {
        'test_message': 'MongoDB connection test successful!',
        'timestamp': os.getenv('COMPUTERNAME', 'unknown'),
        'test_id': 'TEST_001'
    }

    result = test_collection.insert_one(test_doc)
    print(f"✅ MongoDB connected successfully!")
    print(f"✅ Document inserted with ID: {result.inserted_id}")

    # List collections
    collections = db.list_collection_names()
    print(f"✅ Collections in database: {collections}")

    client.close()

except Exception as e:
    print(f"❌ MongoDB connection failed: {e}")