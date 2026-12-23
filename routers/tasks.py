from fastapi import APIRouter,Depends,HTTPException,Query,status
from sqlalchemy.orm import Session,joinedload
from sqlalchemy import select

from database import get_db
from models import Task
from schemas import TaskCreate,TaskUpdate,TaskResponse,UserWithTaskResponse

router=APIRouter(
    prefix="/tasks",
    tags=["Task"]
)

def get_task_or_404(task_id:int,db:Session=Depends(get_db)):
    task=db.get(Task,task_id)

    return task

def get_task_with_user_or_404(task_id:int,db:Session=Depends(get_db)):
    task=db.execute(select(Task).options(joinedload(Task.user)).where(Task.id==task_id)).scalar_one_or_none()

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="task not found"
        )

    return task

def get_pagination(skip:int=Query(default=0,ge=0),limit:int=Query(default=10,ge=1,le=100)):
    return {"skip":skip,"limit":limit}

@router.post("/",response_model=TaskResponse)
def create_message(task:TaskCreate,db:Session=Depends(get_db)):
    new_message=Task(message=task.message,user_id=task.user_id)

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message

@router.get("/",response_model=list[UserWithTaskResponse])
def get_messages(pagination:dict=Depends(get_pagination),db:Session=Depends(get_db)):
    messages=db.execute(select(Task).options(joinedload(Task.user)).order_by(Task.id).offset(pagination["skip"]).limit(pagination["limit"])).scalars().all()

    return messages

@router.get("/{task_id}",response_model=UserWithTaskResponse)
def get_message(message:Task=Depends(get_task_with_user_or_404)):
    return message

@router.patch("/{task_id}",response_model=TaskResponse)
def update_message(message_upd:TaskUpdate,message:Task=Depends(get_task_or_404),db:Session=Depends(get_db)):
    changes=message_upd.model_dump(exclude_unset=True,exclude_none=True)

    for f,v in changes.items():
        setattr(message,f,v)

    db.commit()
    db.refresh(message)

    return message

@router.delete("/{task_id}")
def delete_message(message:Task=Depends(get_task_or_404),db:Session=Depends(get_db)):
    db.delete(message)

    db.commit()
    return {
        "message":"deleted"
    }
