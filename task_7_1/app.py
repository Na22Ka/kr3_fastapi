import secrets
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Task 7.1 - RBAC")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

SECRET_KEY = "rbac-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()

ROLE_PERMISSIONS = {
    "admin":  ["create", "read", "update", "delete"],
    "user":   ["read", "update"],
    "guest":  ["read"],
}

fake_users_db: dict[str, dict] = {}


class RegisterRequest(BaseModel):
    username: str
    password: str
    role: Literal["admin", "user", "guest"] = "guest"


class LoginRequest(BaseModel):
    username: str
    password: str


def create_token(username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": username, "role": role, "exp": expire}, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def require_permission(permission: str):
    def checker(user: dict = Depends(get_current_user)):
        role = user.get("role", "guest")
        if permission not in ROLE_PERMISSIONS.get(role, []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role}' does not have '{permission}' permission",
            )
        return user
    return checker

@app.post("/register", status_code=201)
def register(body: RegisterRequest):
    for existing in fake_users_db:
        if secrets.compare_digest(existing, body.username):
            raise HTTPException(status_code=409, detail="User already exists")
    fake_users_db[body.username] = {
        "hashed_password": pwd_context.hash(body.password),
        "role": body.role,
    }
    return {"message": f"User '{body.username}' registered with role '{body.role}'"}


@app.post("/login")
def login(body: LoginRequest):
    found = None
    for existing in fake_users_db:
        if secrets.compare_digest(existing, body.username):
            found = existing
            break
    if found is None:
        raise HTTPException(status_code=404, detail="User not found")
    if not pwd_context.verify(body.password, fake_users_db[found]["hashed_password"]):
        raise HTTPException(status_code=401, detail="Authorization failed")
    token = create_token(found, fake_users_db[found]["role"])
    return {"access_token": token, "token_type": "bearer"}

@app.get("/protected_resource")
def protected_resource(user: dict = Depends(require_permission("read"))):
    """Accessible by admin, user, guest (all roles with 'read')."""
    return {"message": "Access granted", "user": user["sub"], "role": user["role"]}


@app.post("/resource")
def create_resource(user: dict = Depends(require_permission("create"))):
    """Admin only: create a resource."""
    return {"message": "Resource created", "by": user["sub"]}


@app.put("/resource/{resource_id}")
def update_resource(resource_id: int, user: dict = Depends(require_permission("update"))):
    """Admin and user: update a resource."""
    return {"message": f"Resource {resource_id} updated", "by": user["sub"]}


@app.delete("/resource/{resource_id}")
def delete_resource(resource_id: int, user: dict = Depends(require_permission("delete"))):
    """Admin only: delete a resource."""
    return {"message": f"Resource {resource_id} deleted", "by": user["sub"]}
