import os
import secrets
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from passlib.context import CryptContext
from pydantic import BaseModel

MODE = os.getenv("MODE", "DEV").upper()
DOCS_USER = os.getenv("DOCS_USER", "docsadmin")
DOCS_PASSWORD = os.getenv("DOCS_PASSWORD", "docspass")

if MODE not in ("DEV", "PROD"):
    raise RuntimeError(f"Invalid MODE='{MODE}'. Must be DEV or PROD.")

app = FastAPI(
    title="Task 6.3 - Docs by ENV",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

security = HTTPBasic()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
fake_users_db: dict = {}


class UserBase(BaseModel):
    username: str


class User(UserBase):
    password: str


class UserInDB(UserBase):
    hashed_password: str


def verify_docs_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    correct_user = secrets.compare_digest(credentials.username, DOCS_USER)
    correct_pass = secrets.compare_digest(credentials.password, DOCS_PASSWORD)
    if not (correct_user and correct_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials


def auth_user(credentials: HTTPBasicCredentials = Depends(security)):
    user = None
    for db_username, db_user in fake_users_db.items():
        if secrets.compare_digest(credentials.username, db_username):
            user = db_user
            break

    if user is None:
        hashed = "$2b$12$dummyhashfordummyuser12345678901234567890"
    else:
        hashed = user.hashed_password

    if not pwd_context.verify(credentials.password, hashed):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return user


if MODE == "DEV":
    @app.get("/docs", include_in_schema=False, dependencies=[Depends(verify_docs_credentials)])
    def custom_docs():
        return get_swagger_ui_html(openapi_url="/openapi.json", title="API Docs")

    @app.get("/openapi.json", include_in_schema=False, dependencies=[Depends(verify_docs_credentials)])
    def custom_openapi():
        return get_openapi(title=app.title, version="0.1.0", routes=app.routes)

else:
    @app.get("/docs", include_in_schema=False)
    def no_docs():
        raise HTTPException(status_code=404)

    @app.get("/openapi.json", include_in_schema=False)
    def no_openapi():
        raise HTTPException(status_code=404)

    @app.get("/redoc", include_in_schema=False)
    def no_redoc():
        raise HTTPException(status_code=404)


@app.post("/register", status_code=201)
def register(user: User):
    if user.username in fake_users_db:
        raise HTTPException(status_code=409, detail="User already exists")
    fake_users_db[user.username] = UserInDB(
        username=user.username,
        hashed_password=pwd_context.hash(user.password),
    )
    return {"message": f"User '{user.username}' registered successfully"}


@app.get("/login")
def login(current_user: UserInDB = Depends(auth_user)):
    return {"message": f"Welcome, {current_user.username}!"}