"""FHIR Encounter（居家訪視）與 API 格式之間的轉換"""

from datetime import datetime
from typing import Any
from uuid import UUID

from fhir.resources.R4B.encounter import Encounter

from app.schemas.encounter import EncounterCreate, EncounterOut

ENCOUNTER_ID_SYSTEM = "https://example.org/hoso-care/encounter"
TWCORE_ENCOUNTER_PROFILE = (
    "https://twcore.mohw.gov.tw/ig/twcore/StructureDefinition/Encounter-twcore"
)

_HOME_HEALTH = {
    "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
    "code": "HH",
    "display": "home health",
}

TRANSITIONS: dict[str, set[str]] = {
    "planned": {"in-progress", "cancelled"},
    "in-progress": {"finished"},
}


def encounter_identifier(patient_id: str, request_id: UUID) -> str:
    return f"{patient_id}:{request_id}"


def to_fhir_encounter(
    data: EncounterCreate, patient_id: str, episode_id: str | None = None
) -> dict[str, Any]:
    resource: dict[str, Any] = {
        "resourceType": "Encounter",
        "meta": {"profile": [TWCORE_ENCOUNTER_PROFILE]},
        "identifier": [
            {
                "system": ENCOUNTER_ID_SYSTEM,
                "value": encounter_identifier(patient_id, data.request_id),
            }
        ],
        "status": "planned",
        "class": _HOME_HEALTH,
        "subject": {"reference": f"Patient/{patient_id}"},
        "period": {"start": _format(data.scheduled)},
        "reasonCode": [{"text": data.reason}],
    }

    if episode_id:
        resource["episodeOfCare"] = [{"reference": f"EpisodeOfCare/{episode_id}"}]
    return resource


def apply_status(
    current: dict[str, Any], new_status: str, practitioner_id: str, now: datetime
) -> dict[str, Any]:
    """改變訪視狀態，開始和結束時一併記錄時間"""
    updated = {**current, "status": new_status}
    if new_status == "in-progress":
        updated["period"] = {"start": _format(now)}
        updated["participant"] = [{"individual": {"reference": f"Practitioner/{practitioner_id}"}}]
    elif new_status == "finished":
        updated["period"] = {**current.get("period", {}), "end": _format(now)}
    return updated


def to_encounter_out(resource: dict[str, Any]) -> EncounterOut:
    encounter = Encounter.model_validate(resource)
    if encounter.id is None or encounter.meta is None or encounter.meta.versionId is None:
        raise ValueError("Encounter 缺少 id 或版本")

    start = end = None
    if encounter.period:
        start = encounter.period.start.isoformat() if encounter.period.start else None
        end = encounter.period.end.isoformat() if encounter.period.end else None

    practitioner_id = None
    if encounter.participant:
        individual = encounter.participant[0].individual
        if individual and individual.reference:
            practitioner_id = individual.reference.removeprefix("Practitioner/")

    return EncounterOut(
        id=encounter.id,
        status=encounter.status,
        start=start,
        end=end,
        reason=encounter.reasonCode[0].text if encounter.reasonCode else None,
        practitioner_id=practitioner_id,
        version=encounter.meta.versionId,
    )


def _format(value: datetime) -> str:
    return value.isoformat(timespec="seconds")
