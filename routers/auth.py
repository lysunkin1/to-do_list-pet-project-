from fastapi import APIRouter,Depends,HTTPException,status,Body
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime,timezone
import uuid

from database import get_db
from models import User,RefreshToken
from schemas import UserLogin
from security import verify_password,create_access_token,save_refresh_token,verify_refresh_token

router=APIRouter(
    prefix="/auth",
    tags=["AUTH"]
)

@router.post("/login")
def login(credentials:UserLogin,db:Session=Depends(get_db)):
    user=db.execute(select(User).where(User.username==credentials.username)).scalar_one_or_none()

    if user is None or user.hashed_password is None or not verify_password(credentials.password,user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="incorrect user or password"
        )

    try:
        family_id=str(uuid.uuid4())

        access_token=create_access_token(data={"sub":str(user.id)})

        refresh_token=save_refresh_token(db,user.id,family_id)

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "access_token":access_token,
        "refresh_token":refresh_token,
        "token_type":"bearer"
    }


@router.post("/refresh")
def refresh_access_token(refresh_token:str=Body(embed=True),db:Session=Depends(get_db)):
    db_token=verify_refresh_token(db,refresh_token)

    if db_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid token"
        )

    try:
        if db_token.expires_at <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="expired token"
            )

        if db_token.revoked:
            tokens=db.execute(select(RefreshToken).where(RefreshToken.family_id==db_token.family_id)).scalars().all()

            for token in tokens:
                token.revoked=True

            db.commit()

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="refresh token reuse detected"
            )

        user_id=db_token.user_id
        family_id=db_token.family_id

        db_token.revoked=True

        new_refresh_token=save_refresh_token(db,user_id,family_id)

        new_access_token=create_access_token(data={"sub":str(user_id)})

        db.commit()

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        raise

    return {
        "access_token":new_access_token,
        "refresh_token":new_refresh_token,
        "token_type":"bearer"
    }

@router.post("/logout")
def logout(refresh_token: str = Body(embed=True),db: Session = Depends(get_db)):
    db_token = verify_refresh_token(db, refresh_token)

    if (db_token is None or db_token.revoked or
            db_token.expires_at <= datetime.now(timezone.utc)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    db_token.revoked = True

    db.commit()

    return {"message": "Successfully logged out"}