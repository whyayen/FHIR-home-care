import asyncio
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.auth import ActorDep, require_role
from app.fhir.client import FhirError
from app.fhir.mappers.observation import (
    OBSERVATION_ID_SYSTEM,
    to_fhir_observations,
    to_observation_out,
)
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.schemas.observation import ObservationOut, VitalsCreate

# 臨床資料只開放給醫師和護理師
router = APIRouter(
    prefix="/patients/{patient_id}/observations",
    tags=["observations"],
    dependencies=[Depends(require_role("doctor", "nurse"))],
)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_observations(
    patient_id: str,
    data: VitalsCreate,
    actor: ActorDep,
    fhir: FhirClientDep,
    response: Response,
) -> list[ObservationOut]:
    await fhir.read("Patient", patient_id)
    observations = to_fhir_observations(data, patient_id, actor.practitioner_id)

    results = await asyncio.gather(
        *(fhir.validate("Observation", resource) for _, resource in observations)
    )
    errors = [message for messages in results for message in messages]
    if errors:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"TW Core 驗證失敗：{'；'.join(errors)}"
        )

    entries = [
        {
            "resource": resource,
            "request": {
                "method": "POST",
                "url": "Observation",
                "ifNoneExist": urlencode({"identifier": token(OBSERVATION_ID_SYSTEM, identifier)}),
            },
        }
        for identifier, resource in observations
    ]
    try:
        saved = await fhir.transaction(entries)
    except FhirError as exc:
        if exc.status_code == status.HTTP_409_CONFLICT:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "相同的量測資料正在處理中，請稍後再試"
            ) from exc
        raise

    # 全部都是已存在的資料（重送）時回 200
    if not any(entry["response"]["status"].startswith("201") for entry in saved):
        response.status_code = status.HTTP_200_OK

    outputs = (to_observation_out(entry["resource"]) for entry in saved)
    return [output for output in outputs if output is not None]


@router.get("")
async def list_observations(
    patient_id: str,
    fhir: FhirClientDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[ObservationOut]:
    """最新的在前面"""
    # read 會檢查 id 格式與病患是否存在
    await fhir.read("Patient", patient_id)
    bundle = await fhir.search(
        "Observation",
        {
            "subject": f"Patient/{patient_id}",
            "category": "vital-signs",
            "_sort": "-date",
            "_count": limit,
        },
    )
    outputs = (to_observation_out(entry["resource"]) for entry in bundle.get("entry", []))
    return [output for output in outputs if output is not None]
