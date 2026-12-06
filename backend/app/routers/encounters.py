from datetime import UTC, datetime
from typing import Annotated, Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.auth import ActorDep, require_role
from app.etag import etag, require_match, update_if_unchanged
from app.fhir.client import FhirClient, FhirError, FhirNotFoundError
from app.fhir.mappers.encounter import (
    ENCOUNTER_ID_SYSTEM,
    TRANSITIONS,
    apply_status,
    encounter_identifier,
    to_encounter_out,
    to_fhir_encounter,
)
from app.fhir.mappers.practitioner import ALL_ROLES
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.routers.episodes import find_active_episode
from app.schemas.encounter import EncounterCreate, EncounterOut, EncounterStatusUpdate

LIST_LIMIT = 50

# 排訪視、查看、取消開放給所有角色；開始和結束限醫師、護理師
router = APIRouter(
    prefix="/patients/{patient_id}/encounters",
    tags=["encounters"],
    dependencies=[Depends(require_role(*ALL_ROLES))],
)


async def read_patient_encounter(
    fhir: FhirClient, patient_id: str, encounter_id: str
) -> dict[str, Any]:
    """讀取訪視，不屬於這位病患的一律視為找不到"""
    encounter = await fhir.read("Encounter", encounter_id)
    if encounter.get("subject", {}).get("reference") != f"Patient/{patient_id}":
        raise FhirNotFoundError(f"病患沒有這次訪視：{encounter_id}", status_code=404)
    return encounter


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_encounter(
    patient_id: str, data: EncounterCreate, fhir: FhirClientDep, response: Response
) -> EncounterOut:
    await fhir.read("Patient", patient_id)
    episode = await find_active_episode(fhir, patient_id)
    resource = to_fhir_encounter(data, patient_id, episode["id"] if episode else None)
    await _validate(fhir, resource)

    identifier = encounter_identifier(patient_id, data.request_id)
    try:
        result = await fhir.create(
            "Encounter",
            resource,
            if_none_exist=urlencode({"identifier": token(ENCOUNTER_ID_SYSTEM, identifier)}),
        )
    except FhirError as exc:
        if exc.status_code == status.HTTP_409_CONFLICT:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "相同的訪視正在處理中，請稍後再試"
            ) from exc
        raise

    saved = to_encounter_out(result.resource)
    if not result.created:
        # 訪視開始後時間會改變，所以只有還沒開始時才比對內容
        sent = to_encounter_out({**resource, "id": saved.id, "meta": {"versionId": saved.version}})
        if saved.status == "planned" and saved != sent:
            raise HTTPException(status.HTTP_409_CONFLICT, "這個 request_id 已用於內容不同的訪視")
        response.status_code = status.HTTP_200_OK
    return saved


@router.get("")
async def list_encounters(patient_id: str, fhir: FhirClientDep) -> list[EncounterOut]:
    await fhir.read("Patient", patient_id)
    bundle = await fhir.search(
        "Encounter",
        {"subject": f"Patient/{patient_id}", "_sort": "-date", "_count": LIST_LIMIT},
    )
    return [to_encounter_out(entry["resource"]) for entry in bundle.get("entry", [])]


@router.patch("/{encounter_id}")
async def update_encounter_status(
    patient_id: str,
    encounter_id: str,
    data: EncounterStatusUpdate,
    actor: ActorDep,
    fhir: FhirClientDep,
    response: Response,
    if_match: Annotated[str | None, Header()] = None,
) -> EncounterOut:
    if data.status != "cancelled" and actor.role == "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "目前的角色沒有權限執行此操作")

    current = await read_patient_encounter(fhir, patient_id, encounter_id)
    before = to_encounter_out(current)
    require_match(if_match, before.version)

    if data.status not in TRANSITIONS.get(before.status, set()):
        raise HTTPException(status.HTTP_409_CONFLICT, "訪視目前的狀態不能執行這個操作")

    # 一位病患同時只能有一個進行中的訪視。先查再寫，不是原子操作
    if data.status == "in-progress":
        bundle = await fhir.search(
            "Encounter", {"subject": f"Patient/{patient_id}", "status": "in-progress"}
        )
        if bundle.get("entry"):
            raise HTTPException(status.HTTP_409_CONFLICT, "這位病患已經有進行中的訪視")

    resource = apply_status(current, data.status, actor.practitioner_id, datetime.now(UTC))
    await _validate(fhir, resource)

    saved = await update_if_unchanged(fhir, "Encounter", encounter_id, resource, before.version)

    encounter = to_encounter_out(saved)
    response.headers["ETag"] = etag(encounter.version)
    return encounter


async def _validate(fhir: FhirClient, resource: dict[str, Any]) -> None:
    errors = await fhir.validate("Encounter", resource)
    if errors:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"TW Core 驗證失敗：{'；'.join(errors)}"
        )
