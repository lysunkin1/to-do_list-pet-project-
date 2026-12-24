from fastapi import APIRouter,Depends,HTTPException,status,Query
from sqlalchemy.orm import Session,selectinload
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database import get_db
from models import User
from schemas import UserCreate,UserUpdate,UserResponse,TasksWithUserResponse
from dependencies import get_current_user
from security import hash_password

router=APIRouter(
    prefix="/users",
    tags=["User"]
)

def get_user_or_404(user_id:int,db:Session=Depends(get_db)):
    user=db.get(User,user_id)

    return user

def get_user_with_task_or_404(user_id:int,db:Session=Depends(get_db)):
    user=db.execute(select(User).options(selectinload(User.tasks)).where(User.id==user_id)).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user

def get_pagination(skip:int=Query(default=0,ge=0),limit:int=Query(default=10,ge=1,le=100)):
    return {"skip":skip,"limit":limit}

@router.post("/",response_model=UserResponse)
def create_user(user:UserCreate,db:Session=Depends(get_db)):
    existing_user = db.scalar(select(User).where(User.username == user.username))

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="username already exist"
        )

    new_user=User(username=user.username,hashed_password=hash_password(user.password))

    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="username already exist"
        )

    db.refresh(new_user)

    return new_user

@router.get("/",response_model=list[TasksWithUserResponse])
def get_users(pagination:dict=Depends(get_pagination),db:Session=Depends(get_db)):
    users=db.execute(select(User).options(selectinload(User.tasks)).order_by(User.id).offset(pagination["skip"]).limit(pagination["limit"])).scalars().all()

    return users

@router.get("/me",response_model=TasksWithUserResponse)
def get_me(current_user:User=Depends(get_current_user)):
    return current_user

@router.get("/{user_id}",response_model=TasksWithUserResponse)
def get_user(user:User=Depends(get_user_with_task_or_404)):
    return user

@router.patch("/{user_id}",response_model=UserResponse)
def update_user(user_upd:UserUpdate,user:User=Depends(get_user_or_404),current_user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if user.id!=current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="you can not update another user`s profile"
        )

    changes = user_upd.model_dump(exclude_none=True, exclude_unset=True)

    if "username" in changes:
        existing_user=db.scalar(select(User).where(User.username==changes["username"],User.id!=user.id))

        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="username already exist"
            )

    for f,v in changes.items():
        setattr(user,f,v)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="username already exist"
        )

    db.refresh(user)

    return user

@router.delete("/{user_id}")
def delete_user(user:User=Depends(get_user_or_404),current_user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if user.id!=current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="you cannot delete another user`s profile"
        )
    db.delete(user)
    db.commit()

    return {
        "message":"deleted"
    }