from pydantic import BaseModel


class User(BaseModel):
    name: str
    password: str
    email: str


class Login(BaseModel):
    name: str
    password: str
