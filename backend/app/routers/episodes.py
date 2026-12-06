import asyncio
from datetime import date
from typing import Annotated, Any
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status

from app.auth import ActorDep, require_role
from app.etag import etag, require_match, update_if_unchanged
from app.fhir.client import FhirClient, FhirError, FhirNotFoundError
from app.fhir.mappers.episode import (
    EPISODE_ID_SYSTEM,
    SEQUENCE_ID_SYSTEM,
    condition_reference,
    episode_identifier,
    finish_episode,
    next_sequence,
    sequence_identifier,
    to_episode_out,
    to_fhir_condition,
    to_fhir_episode,
)
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.schemas.episode import EpisodeCreate, EpisodeOut, EpisodeStatusUpdate

LIST_LIMIT = 50
# 計算收案次數時要讀到病患的所有收案
SEQUENCE_SEARCH_LIMIT = 200

# 收案資料含診斷，只開放給醫師和護理師查看，收案和結案限醫師
router = APIRouter(
    prefix="/patients/{patient_id}/episodes",
    tags=["episodes"],
    dependencies=[Depends(require_role("doctor", "nurse"))],
)
DOCTOR_ONLY = [Depends(require_role("doctor"))]


async def find_active_episode(fhir: FhirClient, patient_id: str) -> dict[str, Any] | None:
    bundle = await fhir.search("EpisodeOfCare", _active_criteria(patient_id))
    entries = bundle.get("entry", [])
    return entries[0]["resource"] if entries else None


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=DOCTOR_ONLY)
async def create_episode(
    patient_id: str,
    data: EpisodeCreate,
    actor: ActorDep,
    fhir: FhirClientDep,
    response: Response,
) -> EpisodeOut:
    await fhir.read("Patient", patient_id)
    identifier = episode_identifier(patient_id, data.request_id)

    existing = await _search_episodes(fhir, {"identifier": token(EPISODE_ID_SYSTEM, identifier)})
    if existing:
        _check_same_content(existing[0], data)
        response.status_code = status.HTTP_200_OK
        return existing[0]

    bundle = await fhir.search(
        "EpisodeOfCare", {"patient": f"Patient/{patient_id}", "_count": SEQUENCE_SEARCH_LIMIT}
    )
    previous = [entry["resource"] for entry in bundle.get("entry", [])]
    if any(item["status"] == "active" for item in previous):
        raise _already_active()
    sequence = next_sequence(previous)

    temporary_reference = f"urn:uuid:{uuid4()}"
    condition = to_fhir_condition(data, patient_id, actor.practitioner_id, sequence)
    episode = to_fhir_episode(
        data, patient_id, actor.practitioner_id, sequence, temporary_reference
    )
    await _validate(fhir, ("Condition", condition), ("EpisodeOfCare", episode))

    criteria = urlencode(
        {"identifier": token(SEQUENCE_ID_SYSTEM, sequence_identifier(patient_id, sequence))}
    )
    entries = [
        {
            "fullUrl": temporary_reference,
            "resource": condition,
            "request": {"method": "POST", "url": "Condition", "ifNoneExist": criteria},
        },
        {
            "resource": episode,
            "request": {"method": "POST", "url": "EpisodeOfCare", "ifNoneExist": criteria},
        },
    ]
    try:
        saved_condition, saved_episode = await fhir.transaction(entries)
    except FhirError as exc:
        if exc.status_code == status.HTTP_409_CONFLICT:
            raise HTTPException(
                status.HTTP_409_CONFLICT, "這位病患的收案資料正在處理中，請重新整理後確認"
            ) from exc
        if exc.status_code == status.HTTP_412_PRECONDITION_FAILED:
            raise _already_active() from exc
        raise

    result = to_episode_out(saved_episode["resource"], saved_condition["resource"])
    if not saved_episode["response"]["status"].startswith("201"):
        if _identifier_of(saved_episode["resource"]) != identifier:
            raise _already_active()
        response.status_code = status.HTTP_200_OK
    return result


@router.get("")
async def list_episodes(patient_id: str, fhir: FhirClientDep) -> list[EpisodeOut]:
    await fhir.read("Patient", patient_id)
    return await _search_episodes(
        fhir, {"patient": f"Patient/{patient_id}", "_sort": "-date", "_count": LIST_LIMIT}
    )


@router.patch("/{episode_id}", dependencies=DOCTOR_ONLY)
async def update_episode_status(
    patient_id: str,
    episode_id: str,
    data: EpisodeStatusUpdate,
    fhir: FhirClientDep,
    response: Response,
    if_match: Annotated[str | None, Header()] = None,
) -> EpisodeOut:
    current = await fhir.read("EpisodeOfCare", episode_id)
    if current.get("patient", {}).get("reference") != f"Patient/{patient_id}":
        raise FhirNotFoundError(f"病患沒有這筆收案：{episode_id}", status_code=404)

    version = current["meta"]["versionId"]
    require_match(if_match, version)
    if current["status"] != "active":
        raise HTTPException(status.HTTP_409_CONFLICT, "只有收案中的資料可以結案")

    open_visits = await fhir.search(
        "Encounter", {"subject": f"Patient/{patient_id}", "status": "planned,in-progress"}
    )
    if open_visits.get("entry"):
        raise HTTPException(status.HTTP_409_CONFLICT, "還有未完成的訪視，請先結束或取消")

    resource = finish_episode(current, date.today())
    await _validate(fhir, ("EpisodeOfCare", resource))
    saved = await update_if_unchanged(fhir, "EpisodeOfCare", episode_id, resource, version)

    condition = None
    if reference := condition_reference(saved):
        condition = await fhir.read("Condition", reference.removeprefix("Condition/"))
    episode = to_episode_out(saved, condition)
    response.headers["ETag"] = etag(episode.version)
    return episode


async def _search_episodes(fhir: FhirClient, params: dict[str, Any]) -> list[EpisodeOut]:
    # _include 讓診斷和收案資料在同一次搜尋回傳
    bundle = await fhir.search("EpisodeOfCare", {**params, "_include": "EpisodeOfCare:condition"})
    resources = [entry["resource"] for entry in bundle.get("entry", [])]
    conditions = {f"Condition/{r['id']}": r for r in resources if r["resourceType"] == "Condition"}
    return [
        to_episode_out(r, conditions.get(condition_reference(r) or ""))
        for r in resources
        if r["resourceType"] == "EpisodeOfCare"
    ]


async def _validate(fhir: FhirClient, *resources: tuple[str, dict[str, Any]]) -> None:
    results = await asyncio.gather(*(fhir.validate(kind, body) for kind, body in resources))
    errors = [message for messages in results for message in messages]
    if errors:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"TW Core 驗證失敗：{'；'.join(errors)}"
        )


def _active_criteria(patient_id: str) -> dict[str, str]:
    return {"patient": f"Patient/{patient_id}", "status": "active"}


def _identifier_of(episode: dict[str, Any]) -> str | None:
    for identifier in episode.get("identifier", []):
        if identifier.get("system") == EPISODE_ID_SYSTEM:
            return identifier.get("value")
    return None


def _check_same_content(saved: EpisodeOut, data: EpisodeCreate) -> None:
    before = (saved.start, saved.diagnosis_code, saved.diagnosis_name)
    if before != (data.start.isoformat(), data.diagnosis_code, data.diagnosis_name):
        raise HTTPException(status.HTTP_409_CONFLICT, "這個 request_id 已用於內容不同的收案")


def _already_active() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "這位病患已經在收案中")
