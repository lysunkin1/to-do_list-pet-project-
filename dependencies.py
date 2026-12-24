from fastapi import Depends,HTTPException,status
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from sqlalchemy.orm import Session

from database import get_db
from models import User
from security import decode_access_token

bearer_scheme=HTTPBearer(auto_error=False)

def get_token(auth_data:HTTPAuthorizationCredentials|None=Depends(bearer_scheme)):
    if auth_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="not authenticated",
            headers={"WWW-Authenticate":"Bearer"}
        )
    return auth_data.credentials

def get_payload(token:str=Depends(get_token)):
    payload=decode_access_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid token",
            headers={"WWW-Authenticate":"Bearer"}
        )
    return payload

def get_current_user(payload:dict=Depends(get_payload),db:Session=Depends(get_db)):
    try:
        user_id=int(payload["sub"])
    except(KeyError,ValueError,TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid token",
            headers={"WWW-Authenticate":"Bearer"}
        )
    user=db.get(User,user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="user not found",
            headers={"WWW-Authenticate":"Bearer"}
        )
    return user