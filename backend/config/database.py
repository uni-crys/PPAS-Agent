import os

from pymongo import MongoClient

MONGO_DETAILS = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "users_db")

client = MongoClient(MONGO_DETAILS)

db = client[MONGO_DB_NAME]

collection_name_user = db['user_collection']

collection_name_model = db['model_collection']

collection_name_model_training = db['model_training_collection']

collection_name_etf_data = db['etf_data_collection']

collection_name_training_jobs = db['training_jobs']

collection_name_trained_models = db['trained_models']

collection_name_predictions = db['predictions']
