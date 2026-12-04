from fastapi import APIRouter, FastAPI

from app.routers import health

app = FastAPI(title="在宅照護 API")

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)

app.include_router(api_router)
