from pydantic import BaseModel


class Model(BaseModel):
    user: str
    modelnumber: str
    modeltype: str
    trainingtime: str
    starttime: str
    finishtime: str
    stock: str
    hyperparameter: object
    note: str


class ModelModify(BaseModel):
    modelnumber: str
    operation: str


class ModelSelection(BaseModel):
    modeltype: str
    stock: str


class ModelTraining(BaseModel):
    modelnumber: str
    lossgraph: str
    accuracygraph: str
    mse: str
    accuracy: str
    mse_list: list
    acc_list: list
    deploy: str
