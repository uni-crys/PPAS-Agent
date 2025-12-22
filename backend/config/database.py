from pymongo import MongoClient

MONGO_DETAILS = 'mongodb+srv://admin:admin123@users.0fjh4fa.mongodb.net/?retryWrites=true&w=majority&appName=Users'

client = MongoClient(MONGO_DETAILS)

db = client.users_db

collection_name_user = db['user_collection']

collection_name_model = db['model_collection']

collection_name_model_training = db['model_training_collection']

collection_name_etf_data = db['etf_data_collection']
