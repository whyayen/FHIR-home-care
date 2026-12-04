from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.config import Settings, get_settings

HEALTH_TIMEOUT_SECONDS = 5.0

router = APIRouter(tags=["health"])

SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("/health")
async def health_check(settings: SettingsDep) -> dict[str, str]:
    """確認 FastAPI 本身以及它到 FHIR server 的連線"""
    try:
        async with httpx.AsyncClient(timeout=HEALTH_TIMEOUT_SECONDS) as client:
            response = await client.get(
                f"{settings.fhir_base_url}/metadata",
                params={"_summary": "true"},  # 只要精簡版的 CapabilityStatement
                headers={"Accept": "application/fhir+json"},
            )
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="無法連線到 FHIR server",
        ) from exc

    return {"status": "healthy"}
