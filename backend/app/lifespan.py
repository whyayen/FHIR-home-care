from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Request

from app.config import get_settings
from app.fhir.client import FhirClient


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    settings = get_settings()

    async with httpx.AsyncClient(
        base_url=settings.fhir_base_url,
        timeout=settings.fhir_timeout_seconds,
        headers={"Accept": "application/fhir+json"},
    ) as client:
        app.state.fhir_http = client
        yield
    # 離開 async with：伺服器關閉時釋放連線


def get_fhir_http(request: Request) -> httpx.AsyncClient:
    return request.app.state.fhir_http


FhirHttpDep = Annotated[httpx.AsyncClient, Depends(get_fhir_http)]


def get_fhir_client(http: FhirHttpDep) -> FhirClient:
    return FhirClient(http)


FhirClientDep = Annotated[FhirClient, Depends(get_fhir_client)]
