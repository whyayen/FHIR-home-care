import logging

from fastapi import APIRouter, FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.fhir.client import FhirError, FhirNotFoundError, FhirUnavailableError
from app.lifespan import lifespan
from app.routers import encounters, episodes, health, observations, patients

logger = logging.getLogger(__name__)

app = FastAPI(title="居家照護 API", lifespan=lifespan)


@app.exception_handler(FhirError)
async def handle_fhir_error(request: Request, exc: FhirError) -> JSONResponse:
    if isinstance(exc, FhirNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
        detail = "找不到資料"
    elif isinstance(exc, FhirUnavailableError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        detail = "無法連線到 FHIR server"
        logger.error("FHIR server 無法使用：%s %s", request.method, request.url.path, exc_info=exc)
    else:
        status_code = status.HTTP_502_BAD_GATEWAY
        detail = "FHIR server 處理請求失敗"
        logger.error(
            "FHIR 錯誤：%s %s -> %s %s",
            request.method,
            request.url.path,
            exc.status_code,
            exc,
        )

    return JSONResponse(status_code=status_code, content={"detail": detail})


api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(patients.router)
api_router.include_router(episodes.router)
api_router.include_router(encounters.router)
api_router.include_router(observations.router)

app.include_router(api_router)
