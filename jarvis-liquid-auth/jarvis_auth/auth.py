import os
import re
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from .db import get_connection, init_db

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
password_hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)

SECRET_KEY = os.getenv("JARVIS_AUTH_SECRET", "")
ALGORITHM = "HS256"
TOKEN_MINUTES = int(os.getenv("JARVIS_AUTH_TOKEN_MINUTES", "720"))
COOKIE_NAME = "jarvis_access_token"
COOKIE_SECURE = os.getenv("JARVIS_AUTH_COOKIE_SECURE", "false").lower() == "true"
ALLOW_REGISTRATION = os.getenv("JARVIS_ALLOW_REGISTRATION", "true").lower() == "true"

# Fail early rather than silently using an insecure signing key.
if len(SECRET_KEY) < 32:
    raise RuntimeError(
        "Set JARVIS_AUTH_SECRET to a random secret of at least 32 characters. "
        "Example: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )

init_db()

class RegisterBody(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

def _create_token(user_id: int, email: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def _set_session(response: Response, token: str):
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=TOKEN_MINUTES * 60,
        path="/",
    )

def _public_user(row):
    return {
        "id": row["id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }

def _token_from_request(request: Request, credentials):
    # Cookie is preferred for the same-origin browser UI; Bearer tokens support API clients.
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    return request.cookies.get(COOKIE_NAME)

def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
):
    token = _token_from_request(request, credentials)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or invalid")
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")
    return _public_user(row)

@router.post("/register", status_code=201)
def register(body: RegisterBody, response: Response):
    if not ALLOW_REGISTRATION:
        raise HTTPException(status_code=403, detail="New registrations are disabled")
    full_name = body.full_name.strip()
    email = str(body.email).strip().lower()
    if len(full_name) < 2:
        raise HTTPException(status_code=422, detail="Enter your full name")
    password_hash = password_hasher.hash(body.password)
    try:
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                (full_name, email, password_hash),
            )
            user_id = cur.lastrowid
            row = conn.execute(
                "SELECT id, full_name, email, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            conn.commit()
    except Exception as exc:
        # Avoid returning database details to the browser.
        if "UNIQUE constraint failed" in str(exc):
            raise HTTPException(status_code=409, detail="An account with this email already exists")
        raise
    _set_session(response, _create_token(user_id, email))
    return {"message": "Account created", "user": _public_user(row)}

@router.post("/login")
def login(body: LoginBody, response: Response):
    email = str(body.email).strip().lower()
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    try:
        password_hasher.verify(row["password_hash"], body.password)
    except (VerifyMismatchError, VerificationError):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if password_hasher.check_needs_rehash(row["password_hash"]):
        with get_connection() as conn:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (password_hasher.hash(body.password), row["id"]),
            )
            conn.commit()
    _set_session(response, _create_token(row["id"], row["email"]))
    return {"message": "Signed in", "user": _public_user(row)}

@router.get("/me")
def me(user=Depends(get_current_user)):
    return {"user": user}

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="lax")
    return {"message": "Signed out"}
