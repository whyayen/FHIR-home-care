"""FHIR EpisodeOfCare（收案）、Condition（收案診斷）與 API 格式之間的轉換"""

from datetime import date
from typing import Any
from uuid import UUID

from fhir.resources.R4B.condition import Condition
from fhir.resources.R4B.episodeofcare import EpisodeOfCare

from app.schemas.episode import EpisodeCreate, EpisodeOut

EPISODE_ID_SYSTEM = "https://example.org/hoso-care/episode"
# 這位病患的第幾次收案，收案和它的診斷帶相同的值
SEQUENCE_ID_SYSTEM = "https://example.org/hoso-care/episode-sequence"
TWCORE_CONDITION_PROFILE = (
    "https://twcore.mohw.gov.tw/ig/twcore/StructureDefinition/Condition-twcore"
)
# TW Core 1.0.0 附的代碼表只有少數範例代碼，其他代碼驗證時只會是警告
ICD10_SYSTEM = "https://twcore.mohw.gov.tw/ig/twcore/CodeSystem/icd-10-cm-2023-tw"

_HL7 = "http://terminology.hl7.org/CodeSystem"


def episode_identifier(patient_id: str, request_id: UUID) -> str:
    return f"{patient_id}:{request_id}"


def sequence_identifier(patient_id: str, sequence: int) -> str:
    return f"{patient_id}:{sequence}"


def next_sequence(episodes: list[dict[str, Any]]) -> int:
    used = [
        int(identifier["value"].rpartition(":")[2])
        for episode in episodes
        for identifier in episode.get("identifier", [])
        if identifier.get("system") == SEQUENCE_ID_SYSTEM
    ]
    return max(used, default=0) + 1


def to_fhir_condition(
    data: EpisodeCreate, patient_id: str, practitioner_id: str, sequence: int
) -> dict[str, Any]:
    return {
        "resourceType": "Condition",
        "meta": {"profile": [TWCORE_CONDITION_PROFILE]},
        "identifier": [
            {"system": SEQUENCE_ID_SYSTEM, "value": sequence_identifier(patient_id, sequence)}
        ],
        "clinicalStatus": _concept(f"{_HL7}/condition-clinical", "active"),
        "verificationStatus": _concept(f"{_HL7}/condition-ver-status", "confirmed"),
        "category": [_concept(f"{_HL7}/condition-category", "problem-list-item")],
        "code": {
            "coding": [{"system": ICD10_SYSTEM, "code": data.diagnosis_code}],
            "text": data.diagnosis_name,
        },
        "subject": {"reference": f"Patient/{patient_id}"},
        "recordedDate": data.start.isoformat(),
        "asserter": {"reference": f"Practitioner/{practitioner_id}"},
    }


def to_fhir_episode(
    data: EpisodeCreate,
    patient_id: str,
    practitioner_id: str,
    sequence: int,
    condition_reference: str,
) -> dict[str, Any]:
    return {
        "resourceType": "EpisodeOfCare",
        "identifier": [
            {"system": EPISODE_ID_SYSTEM, "value": episode_identifier(patient_id, data.request_id)},
            {"system": SEQUENCE_ID_SYSTEM, "value": sequence_identifier(patient_id, sequence)},
        ],
        "status": "active",
        "patient": {"reference": f"Patient/{patient_id}"},
        "period": {"start": data.start.isoformat()},
        "careManager": {"reference": f"Practitioner/{practitioner_id}"},
        # AD = admission diagnosis，收案診斷
        "diagnosis": [
            {
                "condition": {"reference": condition_reference},
                "role": _concept(f"{_HL7}/diagnosis-role", "AD"),
            }
        ],
    }


def finish_episode(current: dict[str, Any], today: date) -> dict[str, Any]:
    period = {**current.get("period", {}), "end": today.isoformat()}
    return {**current, "status": "finished", "period": period}


def condition_reference(episode: dict[str, Any]) -> str | None:
    diagnosis = episode.get("diagnosis") or [{}]
    return diagnosis[0].get("condition", {}).get("reference")


def to_episode_out(resource: dict[str, Any], condition: dict[str, Any] | None) -> EpisodeOut:
    episode = EpisodeOfCare.model_validate(resource)
    if episode.id is None or episode.meta is None or episode.meta.versionId is None:
        raise ValueError("EpisodeOfCare 缺少 id 或版本")

    start = end = None
    if episode.period:
        start = episode.period.start.isoformat() if episode.period.start else None
        end = episode.period.end.isoformat() if episode.period.end else None

    practitioner_id = None
    if episode.careManager and episode.careManager.reference:
        practitioner_id = episode.careManager.reference.removeprefix("Practitioner/")

    code = name = None
    if condition:
        concept = Condition.model_validate(condition).code
        if concept:
            code = concept.coding[0].code if concept.coding else None
            name = concept.text

    return EpisodeOut(
        id=episode.id,
        status=episode.status,
        start=start,
        end=end,
        diagnosis_code=code,
        diagnosis_name=name,
        practitioner_id=practitioner_id,
        version=episode.meta.versionId,
    )


def _concept(system: str, code: str) -> dict[str, Any]:
    return {"coding": [{"system": system, "code": code}]}
