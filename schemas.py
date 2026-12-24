from pydantic import BaseModel,ConfigDict,Field

class UserLogin(BaseModel):
    username:str=Field(min_length=1)
    password:str=Field(min_length=8)

class UserCreate(BaseModel):
    username:str=Field(min_length=1)
    password:str=Field(min_length=8)

class UserUpdate(BaseModel):
    username:str|None=Field(default=None,min_length=1)

class TaskInUser(BaseModel):
    id:int
    message:str
    model_config = ConfigDict(from_attributes=True)

class UserResponse(BaseModel):
    id:int
    username:str
    model_config = ConfigDict(from_attributes=True)

class TasksWithUserResponse(UserResponse):
    tasks:list[TaskInUser]=[]

class TaskCreate(BaseModel):
    message:str=Field(min_length=1)
    user_id:int

class TaskUpdate(BaseModel):
    message:str|None=Field(default=None,min_length=1)

class UserInTask(BaseModel):
    id:int
    username:str
    model_config = ConfigDict(from_attributes=True)

class TaskResponse(BaseModel):
    id:int
    message:str
    model_config = ConfigDict(from_attributes=True)

class UserWithTaskResponse(TaskResponse):
    user:UserInTask