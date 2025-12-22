from fastapi import APIRouter
from models.users import User
from models.users import Login
from models.model import Model
from models.model import ModelSelection
from models.model import ModelTraining
from models.model import ModelModify
from config.database import collection_name_user
from config.database import collection_name_model
from config.database import collection_name_model_training
from config.database import collection_name_etf_data
from fastapi.security import HTTPBasic
from jose import jwt
from fastapi.encoders import jsonable_encoder
from fastapi.encoders import jsonable_encoder
from passlib.context import CryptContext
import pandas as pd

# 獲取當前檔案 (route.py) 的目錄，並取得它的上一層目錄 (backend 根目錄)
import os
import sys
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)

# 將 backend 根目錄加入 Python 搜尋路徑中
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# 取得認證
import pprint
import aipaas_sdk
import urllib3
from aipaas_sdk import workspace_client
from aipaas_sdk import mvc_client
from aipaas_sdk import cms_client
from aipaas_sdk import ams_client
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

router = APIRouter()
security = HTTPBasic()


# GET Request Method
SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")


def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)

@router.post('/api/signup')
async def post_signup(user: User):
    data = jsonable_encoder(user)
    
    # 1. 檢查 Email 是否已經被註冊過
    if collection_name_user.find_one({"email": data["email"]}):
        return {"status": False, "message": "Email has been registered"}
    
    # 使用 sha256_crypt 加密
    data["password"] = get_password_hash(data["password"])
    
    # 2. 插入新使用者資料到資料庫
    collection_name_user.insert_one(data)
    
    return {"status": True}


@router.post('/api/login')
async def post_login(login: Login):
    data = jsonable_encoder(login)
    #find user from db
    result = collection_name_user.find_one({'name': login.name})

    # --- print error log ---
    print(f"嘗試登入的使用者: {login.name}")
    print(f"資料庫找到的結果: {result}")
   
    # check the user exist
    if not result:
        print("失敗原因：找不到該使用者")
        return {'status': False, 'message': 'User not found'}
    # check the password
    is_password_correct = False
    db_password = result.get('password')
    
    try:
        # 嘗試雜湊驗證 (如果資料庫存的是雜湊值)
        if pwd_context.verify(login.password, db_password):
            is_password_correct = True
    except Exception as e:
        # 如果格式錯誤 (例如 db 存的是明文)，verify 會噴錯，這裡直接視為驗證失敗
        print(f"加密驗證過程發生錯誤 (可能是密碼格式不正確): {e}")
        is_password_correct = False

    # 4. 回傳結果
    if is_password_correct:
        # 登入成功：產生 JWT Token 並回傳必要資訊
        data = {"name": login.name}
        encoded_jwt = jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)
        return {
            'status': True, 
            'token': encoded_jwt, 
            'user': login.name  # 確保回傳 user 讓前端執行 navigate
        }
    else:
        # 登入失敗
        print(f"失敗原因: 密碼不正確 (資料庫: {db_password}, 輸入: {login.password})")
        return {'status': False, 'message': 'Invalid password'}


@router.post('/deploymentpipeline/')
async def post_signup(user: User):
    result = collection_name_user.find_one({'email': user.email})
    if result:
        return {'status': False}
    else:
        hash_password = get_password_hash(user.password)
        user.password = get_password_hash(user.password)
        result = collection_name_user.insert_one(dict(user))
        return {'status': True}

# 需新增中華管理的api，將model部署上去


@router.post('/modelpipeline/pushmodel')
async def post_modelinfo(model: Model):
    result = collection_name_model.find_one({'modelnumber': model.modelnumber})

    if result:
        return {'status': False}
    else:
        result = collection_name_model.insert_one(dict(model))

        # 從MongoDB中获取包含CSV数据的文档
        document = collection_name_etf_data.find_one({"filename": model.stock})
        if not document:
            return {'status': False, "message": "CSV file not found"}

        df = pd.DataFrame(document['data'])

        # 指定日期范围
        start_date = model.starttime
        end_date = model.finishtime

        if start_date <= df['trade_date'][0]:
            start_date = df['trade_date'][0]
        if end_date >= df['trade_date'].iloc[-1]:
            end_date = df['trade_date'].iloc[-1]

        # 根据日期范围过滤数据
        filtered_df = df[(df['trade_date'] >= start_date)
                         & (df['trade_date'] <= end_date)]
        print(model.stock)
        print('filtered_df')
        print(len(filtered_df))

        # send the model to cht
        print("\n\nlogin")
        auth_obj = aipaas_sdk.auth()
        auth_obj.basic_login(aipaas_url='https://poc-deepflow.inventai.com.tw',
                             aipaas_verify=False,
                             aipaas_http_proxy='',
                             aipaas_https_proxy='',
                             # 輸入帳號密碼
                             aipaas_account='ppas',
                             aipaas_password='adminppas',
                             aipaas_headers={'CF-Access-Client-Id': 'd8803a9d5fa89f96d23303fdfe451f05.access', 'CF-Access-Client-Secret':
                                             '35655aed80ecdb9fbe9ae1c5241d052bfd2c36b5d2a334e342c72e22bbc7d13d', 'accept': 'application/json', 'Content-Type': 'application/json'}
                             )

        print("\n\nget workspace")

        workspace_client_obj = workspace_client(auth_obj)
        # 取得現有工作區'DEMO'
        workspace_obj = workspace_client_obj.get_workspace(
            workspace_name="ppas")

        print("\n\ninit module client")
        mvc_client_obj = mvc_client(auth_obj, workspace_obj)

        print(model.modelnumber)

        # add registry
        try:
            print("\n\nget registry:")
            # 取得現有模型庫't01'
            target_registry = mvc_client_obj.get_registry(
                model_name=model.modelnumber)
        except:
            print("\n\nadd new registry:")
            # 輸入想要建立的模型庫名稱、模型檔格式、模型庫描述、模型庫類別
            target_registry = mvc_client_obj.create_registry(
                model_name=model.modelnumber, model_type='scikit-learn', description=model.note, category='Model')

        pprint.pprint(target_registry.__dict__)

        # add model version
        try:
            print("\n\nget model v1")
            # 取得現有模型版本'v1'
            target_model_version = mvc_client_obj.get_model_version(
                target_registry, 'v1')
        except:
            print("\n\nadd model v1")
            # 輸入想新增的模型版本、模型描述、模型路徑名稱
            target_model_version = mvc_client_obj.create_model_version(
                mvc_registry=target_registry, version='v1', tags='', description=model.note, folder_path='/')

        pprint.pprint(target_model_version.__dict__)

        ams_client_obj = ams_client(auth_obj, workspace_obj)
        cms_client_obj = cms_client(auth_obj, workspace_obj)
        # create api
        try:
            print("\n\nget api")
            # 取得現有api服務
            ams_obj = ams_client_obj.get_api(model.modelnumber)
            pprint.pprint(ams_obj.__dict__)
        except:
            print("\n\nget registry:")
            # 取得現有模型庫't01'
            target_registry = mvc_client_obj.get_registry(
                model_name=model.modelnumber)
            pprint.pprint(target_registry.__dict__)

            print("\n\nget cms:")
            # 取得現有部署場域'Local_New'
            target_cms = cms_client_obj.get_cms(name='Local_New')
            pprint.pprint(target_cms.__dict__)

            print("\n\nget inference image:")
            # 取得推論映像檔'mlflow_cpu_automl:latest'
            target_inference_image = ams_client_obj.get_inference_image(inference_server_name='mlflow_cpu_automl',
                                                                        version='latest')
            pprint.pprint(target_inference_image.__dict__)

            print("\n\ncreate api:")
            # 建立新的模型部署api服務't01api'
            ams_obj = ams_client_obj.create_api(api_name=model.modelnumber,
                                                api_prefix=model.modelnumber,
                                                ams_inference_image=target_inference_image,
                                                cms_cms=target_cms,
                                                mvc_registry=target_registry,
                                                description='',
                                                enable_log_request=True,
                                                enable_log_response=True,
                                                enable_log_elapsed_time=True)
            pprint.pprint(ams_obj.__dict__)

        # print(result)
    return {'status': True}


@router.post('/modelpipeline/getetftime')
async def post_etf_time():
    arr = ['0050', '0052', '0056', '00632R', '00679B', '00878']
    start_time = '2024-01-01'
    end_time = '2000-01-01'

    for stock in arr:
        document = collection_name_etf_data.find_one({"filename": stock})
        if not document:
            return {"message": "CSV file not found"}
        df = pd.DataFrame(document['data'])

        if start_time > df['trade_date'][0]:
            start_time = df['trade_date'][0]
        if end_time < df['trade_date'].iloc[-1]:
            end_time = df['trade_date'].iloc[-1]

    return {'start_time': start_time, 'end_time': end_time}

# 需新增中華部署的api，查看哪些api是部署的


@router.get('/deploymentpipeline/find')
async def get_training_models():
    training_models = collection_name_model_training.find()

    tmpresult = []
    for model in training_models:
        corr_result = {}

        # 获取模型详情
        result = collection_name_model.find_one(
            {'modelnumber': model['modelnumber']})
        if result:
            corr_result['deploy'] = model['deploy']
            corr_result['modelnumber'] = model['modelnumber']
            corr_result['trainingtime'] = result['trainingtime']
            corr_result['accuracy'] = model['accuracy']
            corr_result['mse'] = model['mse']
            corr_result['user'] = result['user']
            corr_result['stock'] = result['stock']
            corr_result['note'] = result['note']
            corr_result['hyperparameter'] = result['hyperparameter']

            tmpresult.append(corr_result)
            # print(model['modelnumber'])

    # print(tmpresult)
    return tmpresult


@router.post('/deploymentpipeline/insert')
async def post_training_models(model: ModelTraining):
    result = collection_name_model_training.insert_one(dict(model))
    # print(result)
    if result:
        return {'status': True}
    else:
        return {'status': False}

# 需新增中華部署的api，部署或下架或刪除，需等待中華開發


@router.post('/deploymentpipeline/modify')
async def modify_training_models(opt: ModelModify):
    query = {'modelnumber': opt.modelnumber}
    print(opt.operation)
    print("\n\nlogin")
    auth_obj = aipaas_sdk.auth()
    auth_obj.basic_login(aipaas_url='https://poc-deepflow.inventai.com.tw',
                         aipaas_verify=False,
                         aipaas_http_proxy='',
                         aipaas_https_proxy='',
                         # 輸入帳號密碼
                         aipaas_account='ppas',
                         aipaas_password='adminppas',
                         aipaas_headers={'CF-Access-Client-Id': 'd8803a9d5fa89f96d23303fdfe451f05.access', 'CF-Access-Client-Secret':
                                         '35655aed80ecdb9fbe9ae1c5241d052bfd2c36b5d2a334e342c72e22bbc7d13d', 'accept': 'application/json', 'Content-Type': 'application/json'}
                         )

    print("\n\nget workspace")
    workspace_client_obj = workspace_client(auth_obj)
    # 取得現有工作區'DEMO'
    workspace_obj = workspace_client_obj.get_workspace(workspace_name="ppas")

    print("\n\ninit module client")

    ams_client_obj = ams_client(auth_obj, workspace_obj)

    if opt.operation == 'Delete':
        result = collection_name_model_training.delete_one(query)

        # delete model versio
        mvc_client_obj = mvc_client(auth_obj, workspace_obj)
        target_registry = mvc_client_obj.get_registry(
            model_name=opt.modelnumber)
        print("\n\ndelete model v1")
        mvc_obj = mvc_client_obj.delete_moodel_version(
            mvc_model_version=opt.modelnumber)
        pprint.pprint(mvc_obj)
        # delete registry
        print("\n\ndelete registry:")
        mvc_obj = mvc_client_obj.delete_registry(target_registry)
        pprint.pprint(mvc_obj)
        print('Delete')
    elif opt.operation == 'Deploy':
        new_values = {'$set': {'deploy': 'Yes'}}
        result = collection_name_model_training.update_one(query, new_values)
        print('Deploy')
        # api version operation(online)
        print("\n\nget api")
        # 取得現有api服務't01api'
        target_api = ams_client_obj.get_api(opt.modelnumber)
        pprint.pprint(target_api.__dict__)

        print("\n\nget api version")
        # 取得現有api服務版本'v1'
        target_api_version = ams_client_obj.get_api_version(
            ams_api=target_api, version='v1')
        pprint.pprint(target_api_version.__dict__)

        print("\n\napi version online")
        if target_api_version.op_status not in ['creating', 'running']:
            ams_obj = ams_client_obj.api_version_operation(ams_api_version=target_api_version,
                                                           online=True,
                                                           api_port='',
                                                           cpu_count=1,
                                                           memory_ingb=1)
            pprint.pprint(ams_obj)

    else:
        print('Remove')
        new_values = {'$set': {'deploy': 'No'}}
        result = collection_name_model_training.update_one(query, new_values)

    print(result)
    if result:
        return {'status': True, 'operation': opt.operation}
    else:
        return {'status': False, 'operation': opt.operation}


@router.post('/predictionpipeline/find')
async def post_selection_models(model: ModelSelection):
    models = collection_name_model.find(
        {'modeltype': model.modeltype, 'stock': model.stock})
    tmpresult = []
    for db_model in models:
        corr_result = {}

        # Get model details
        result = collection_name_model_training.find_one(
            {'modelnumber': db_model['modelnumber']})
        if result and result['deploy'] == 'Yes':
            corr_result['modelnumber'] = db_model['modelnumber']
            tmpresult.append(corr_result)
            print(db_model['modelnumber'])

    print(tmpresult)
    return tmpresult

# 需新增中華部署的api，部署推論


@router.post('/predictionpipeline/predict')
async def predict_price():
    return True


# 以下 for test
# push csv file to mongodb
@router.post("/csv/upload/")
async def upload_csv_file():
    file_path = "./00878.csv"

    filename = '00878'

    df = pd.read_csv(file_path)

    # 将 DataFrame 转换为字典列表
    data = df.to_dict(orient="records")
    # Store the CSV file in MongoDB
    document = {
        "filename": filename,
        "data": data
    }
    result = collection_name_etf_data.insert_one(document)
    print(result)

    return {"message": f"File '{filename}' uploaded successfully"}


# get the dataframe
@router.post("/csv/find/")
async def find_csv_data():
    # 從MongoDB中获取包含CSV数据的文档
    document = collection_name_etf_data.find_one({"filename": '0050'})
    if not document:
        return {"message": "CSV file not found"}

    df = pd.DataFrame(document['data'])
    print(df)

    # 指定日期范围
    start_date = '2013-10-04'
    end_date = '2014-10-15'

    # 根据日期范围过滤数据
    filtered_df = df[(df['trade_date'] >= start_date)
                     & (df['trade_date'] <= end_date)]
    print('filtered_df')
    print(filtered_df)

    return {"data": filtered_df.to_dict(orient="records")}


# to cht
@router.get('/connect')
async def connect_to_cht():
    print("\n\nlogin")
    auth_obj = aipaas_sdk.auth()
    auth_obj.basic_login(aipaas_url='https://poc-deepflow.inventai.com.tw',
                         aipaas_verify=False,
                         aipaas_http_proxy='',
                         aipaas_https_proxy='',
                         # 輸入帳號密碼
                         aipaas_account='ppas',
                         aipaas_password='adminppas',
                         aipaas_headers={'CF-Access-Client-Id': 'd8803a9d5fa89f96d23303fdfe451f05.access', 'CF-Access-Client-Secret':
                                         '35655aed80ecdb9fbe9ae1c5241d052bfd2c36b5d2a334e342c72e22bbc7d13d', 'accept': 'application/json', 'Content-Type': 'application/json'}
                         )

    print("\n\nget workspace")

    workspace_client_obj = workspace_client(auth_obj)
    # 取得現有工作區'DEMO'
    workspace_obj = workspace_client_obj.get_workspace(workspace_name="DEMO")

    print("\n\ninit module client")

    mvc_client_obj = mvc_client(auth_obj, workspace_obj)

    cms_client_obj = cms_client(auth_obj, workspace_obj)

    ams_client_obj = ams_client(auth_obj, workspace_obj)

    return False
