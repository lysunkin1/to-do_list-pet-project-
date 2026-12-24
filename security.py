import os
import jwt
import hashlib
import secrets

from datetime import datetime,timezone,timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from models import RefreshToken
from pwdlib import PasswordHash
from dotenv import load_dotenv
from jwt import InvalidTokenError

load_dotenv()

SECRET_KEY=os.getenv("SECRET_KEY")
ALGORITHM="HS256"

if SECRET_KEY is None:
    raise RuntimeError("secret key is not set")

ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

password_hash=PasswordHash.recommended()

def hash_password(password:str):
    return password_hash.hash(password)

def verify_password(password:str,hashed_password:str):
    return password_hash.verify(password,hashed_password)

def create_access_token(data:dict):
    to_encode=data.copy()

    expire=datetime.now(timezone.utc)+timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp":expire})

    encoded_jwt=jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_jwt

def decode_access_token(token:str):
    try:
        payload=jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require":["sub","exp"]}
        )
        return payload
    except InvalidTokenError:
        return None

def create_refresh_token():
    return secrets.token_urlsafe(64)

def hash_refresh_token(token:str):
    return hashlib.sha3_256(token.encode()).hexdigest()

def save_refresh_token(db:Session,user_id:int,family_id:str):
    refresh_token=create_refresh_token()

    hash_token=hash_refresh_token(refresh_token)

    expires_at=datetime.now(timezone.utc)+timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    db_token=RefreshToken(
        user_id=user_id,
        token_hash=hash_token,
        expires_at=expires_at,
        family_id=family_id
    )
    db.add(db_token)

    return refresh_token

def verify_refresh_token(db:Session,token:str):
    token_hash=hash_refresh_token(token)

    db_token=db.execute(select(RefreshToken).where(RefreshToken.token_hash==token_hash)).scalar_one_or_none()

    if db_token is None:
        return None

    if db_token.expires_at<=datetime.now(timezone.utc):
        return None

    return db_token