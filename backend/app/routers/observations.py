import asyncio
from typing import Annotated, Any, get_args
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.auth import ActorDep, require_role
from app.fhir.client import FhirError
from app.fhir.mappers.observation import (
    OBSERVATION_ID_SYSTEM,
    observation_identifier,
    same_content,
    to_fhir_observations,
    to_observation_out,
)
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.routers.encounters import read_patient_encounter
from app.schemas.observation import ObservationOut, VitalKind, VitalsCreate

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
    sent = [resource for _, resource in observations]

    # 查所有項目，發現碰撞（假設是重送）檢查內容是否有變，如果內容不同就阻擋這次 request
    identifiers = [
        token(OBSERVATION_ID_SYSTEM, observation_identifier(patient_id, data.request_id, kind))
        for kind in get_args(VitalKind)
    ]
    bundle = await fhir.search("Observation", {"identifier": ",".join(identifiers)})
    existing = [entry["resource"] for entry in bundle.get("entry", [])]
    if existing:
        if not same_content(existing, sent):
            raise _request_id_reused()
        response.status_code = status.HTTP_200_OK
        return _to_outputs(existing)

    if data.encounter_id:
        encounter = await read_patient_encounter(fhir, patient_id, data.encounter_id)
        if encounter.get("status") != "in-progress":
            raise HTTPException(status.HTTP_409_CONFLICT, "只能在進行中的訪視記錄量測")

    results = await asyncio.gather(*(fhir.validate("Observation", resource) for resource in sent))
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

    # 上面查完到寫入之間，另一個請求可能已經用同一個 request_id 寫入
    resources = [entry["resource"] for entry in saved]
    if not same_content(resources, sent):
        raise _request_id_reused()

    # 全部都是已存在的資料（重送）時回 200
    if not any(entry["response"]["status"].startswith("201") for entry in saved):
        response.status_code = status.HTTP_200_OK

    return _to_outputs(resources)


@router.get("")
async def list_observations(
    patient_id: str,
    fhir: FhirClientDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[ObservationOut]:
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
    return _to_outputs([entry["resource"] for entry in bundle.get("entry", [])])


def _to_outputs(resources: list[dict[str, Any]]) -> list[ObservationOut]:
    outputs = (to_observation_out(resource) for resource in resources)
    return [output for output in outputs if output is not None]


def _request_id_reused() -> HTTPException:
    return HTTPException(
        status.HTTP_409_CONFLICT, "這個 request_id 已用於內容不同的量測，請確認紀錄後重新送出"
    )
