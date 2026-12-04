"""FHIR Patient 與 API 格式之間的轉換"""

from typing import Any, cast

from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.patient import Patient

from app.schemas.patient import Gender, PatientCreate, PatientOut

MRN_SYSTEM = "https://example.org/hoso-care/mrn"
# 身分證字號，TW Core Patient profile 指定的 system
NATIONAL_ID_SYSTEM = "http://www.moi.gov.tw"

TWCORE_PATIENT_PROFILE = "https://twcore.mohw.gov.tw/ig/twcore/StructureDefinition/Patient-twcore"
IDENTIFIER_TYPE_SYSTEM = "http://terminology.hl7.org/CodeSystem/v2-0203"


def to_patient_out(resource: dict[str, Any]) -> PatientOut:
    patient = Patient.model_validate(resource)
    if patient.id is None:
        raise ValueError("Patient 缺少 id")

    return PatientOut(
        id=patient.id,
        mrn=_find_identifier(patient, MRN_SYSTEM),
        national_id=_find_identifier(patient, NATIONAL_ID_SYSTEM),
        name=_display_name(patient.name or []),
        gender=cast(Gender | None, patient.gender),
        birth_date=str(patient.birthDate) if patient.birthDate else None,
    )


def to_fhir_patient(data: PatientCreate) -> dict[str, Any]:
    """組出符合 TW Core 的 Patient，id 由 FHIR server 產生"""
    identifiers = [_identifier("MR", MRN_SYSTEM, data.mrn)]
    if data.national_id:
        identifiers.append(_identifier("NNxxx", NATIONAL_ID_SYSTEM, data.national_id))

    return {
        "resourceType": "Patient",
        "meta": {"profile": [TWCORE_PATIENT_PROFILE]},
        "identifier": identifiers,
        "name": [{"use": "official", "text": data.name}],
        "gender": data.gender,
        "birthDate": data.birth_date.isoformat(),
    }


def _identifier(type_code: str, system: str, value: str) -> dict[str, Any]:
    return {
        "use": "official",
        "type": {"coding": [{"system": IDENTIFIER_TYPE_SYSTEM, "code": type_code}]},
        "system": system,
        "value": value,
    }


def _find_identifier(patient: Patient, system: str) -> str | None:
    # identifier 可能有多筆（身分證號、病歷號），用 system 分辨
    for identifier in patient.identifier or []:
        if identifier.system == system:
            return identifier.value
    return None


def _display_name(names: list[HumanName]) -> str:
    if not names:
        return ""

    # 優先使用正式姓名，沒有標示就取第一筆
    name = next((n for n in names if n.use == "official"), names[0])
    if name.text:
        return name.text

    # 中文姓名
    return (name.family or "") + "".join(g for g in name.given or [] if g)
