import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Task 6.5 - JWT + Register + Rate Limit")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

SECRET_KEY = "super-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()

fake_users_db: dict[str, str] = {}


class AuthRequest(BaseModel):
    username: str
    password: str


def create_access_token(username: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    try:
        return jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.post("/register", status_code=201)
@limiter.limit("1/minute")
def register(request: Request, body: AuthRequest):
    for existing_username in fake_users_db:
        if secrets.compare_digest(existing_username, body.username):
            raise HTTPException(status_code=409, detail="User already exists")
    fake_users_db[body.username] = pwd_context.hash(body.password)
    return {"message": "New user created"}


@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, body: AuthRequest):
    found_user = None
    for existing_username in fake_users_db:
        if secrets.compare_digest(existing_username, body.username):
            found_user = existing_username
            break

    if found_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if not pwd_context.verify(body.password, fake_users_db[found_user]):
        raise HTTPException(status_code=401, detail="Authorization failed")

    token = create_access_token(found_user)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/protected_resource")
def protected_resource(payload: dict = Depends(verify_token)):
    return {"message": "Access granted", "user": payload.get("sub")}
