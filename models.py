from sqlalchemy import Column,Integer,String,ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class User(Base):
    __tablename__="users"
    id=Column(Integer,primary_key=True)
    username=Column(String,nullable=False,unique=True,index=True)
    hashed_password=Column(String,nullable=False)
    tasks=relationship("Task",back_populates="user",cascade="all,delete-orphan")

class Task(Base):
    __tablename__="tasks"
    id=Column(Integer,primary_key=True)
    message=Column(String,nullable=False,index=True)
    user_id=Column(Integer,ForeignKey("users.id"),nullable=False,index=True)
    user=relationship("User",back_populates="tasks")
