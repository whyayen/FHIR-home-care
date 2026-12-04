import httpx
from fastapi import APIRouter, HTTPException, status

from app.lifespan import FhirHttpDep

HEALTH_TIMEOUT_SECONDS = 5.0

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(client: FhirHttpDep) -> dict[str, str]:
    """確認 FastAPI 本身以及它到 FHIR server 的連線"""
    try:
        response = await client.get(
            "/metadata",
            params={"_summary": "true"},  # 只要精簡版的 CapabilityStatement
            timeout=HEALTH_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="無法連線到 FHIR server",
        ) from exc

    return {"status": "healthy"}
