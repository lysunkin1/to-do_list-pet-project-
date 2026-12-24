import time
from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from fastapi.staticfiles import StaticFiles


from routers.users import router as users_router
from routers.tasks import router as tasks_router
from routers.auth import router as auth_router

app=FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000"],
    allow_credentials=False,
    allow_methods=["POST","GET","PATCH","DELETE"],
    allow_headers=["Content-Type","Authorization"]
)

@app.middleware("http")
async def my_middleware(request:Request,call_next):
    start=time.perf_counter()

    response=await call_next(request)

    elapsed=time.perf_counter()-start

    print(f"{request.method} | {request.url.path} | {response.status_code} | {elapsed:.4f}")

    return response

app.include_router(users_router)
app.include_router(tasks_router)
app.include_router(auth_router)

app.mount("/",StaticFiles(directory=Path(__file__).parent/"frontend",html=True),name="frontend")
