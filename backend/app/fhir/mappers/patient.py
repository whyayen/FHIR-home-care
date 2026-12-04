"""FHIR Patient 與 API 格式之間的轉換"""

from typing import Any, cast

from fhir.resources.R4B.humanname import HumanName
from fhir.resources.R4B.patient import Patient

from app.schemas.patient import Gender, PatientOut

MRN_SYSTEM = "https://example.org/hoso-care/mrn"
# 身分證字號，TW Core Patient profile 指定的 system
NATIONAL_ID_SYSTEM = "http://www.moi.gov.tw"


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
