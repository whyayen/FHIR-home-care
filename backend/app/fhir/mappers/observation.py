"""FHIR Observation（生命徵象）與 API 格式之間的轉換"""

from typing import Any
from uuid import UUID

from fhir.resources.R4B.observation import Observation

from app.schemas.observation import ObservationOut, VitalKind, VitalsCreate

OBSERVATION_ID_SYSTEM = "https://example.org/hoso-care/observation"

_PROFILE_BASE = "https://twcore.mohw.gov.tw/ig/twcore/StructureDefinition/Observation-"
_CATEGORY_SYSTEM = "http://terminology.hl7.org/CodeSystem/observation-category"
_LOINC = "http://loinc.org"
_UCUM = "http://unitsofmeasure.org"

_SYSTOLIC = "8480-6"
_DIASTOLIC = "8462-4"

# 讀取時依 LOINC 代碼判斷項目
_KIND_BY_CODE: dict[str, VitalKind] = {
    "8867-4": "heart_rate",
    "85354-9": "blood_pressure",
    "8310-5": "temperature",
    "2708-6": "spo2",
    "59408-5": "spo2",
}


def observation_identifier(patient_id: str, request_id: UUID, kind: VitalKind) -> str:
    """帶病患 id，不同病患即使用了相同的 request_id 也不會互相比對到"""
    return f"{patient_id}:{request_id}:{kind}"


def to_fhir_observations(
    data: VitalsCreate, patient_id: str, practitioner_id: str
) -> list[tuple[str, dict[str, Any]]]:
    """每個有填的項目產生一筆 Observation，回傳 (識別碼, resource)"""
    results: list[tuple[str, dict[str, Any]]] = []

    def add(kind: VitalKind, profile: str, codes: list[tuple[str, str]], **content: Any) -> None:
        identifier = observation_identifier(patient_id, data.request_id, kind)
        resource = {
            "resourceType": "Observation",
            "meta": {"profile": [f"{_PROFILE_BASE}{profile}-twcore"]},
            "identifier": [{"system": OBSERVATION_ID_SYSTEM, "value": identifier}],
            "status": "final",
            "category": [{"coding": [{"system": _CATEGORY_SYSTEM, "code": "vital-signs"}]}],
            "code": {"coding": [_loinc(code, display) for code, display in codes]},
            "subject": {"reference": f"Patient/{patient_id}"},
            "effectiveDateTime": data.effective.isoformat(timespec="seconds"),
            "performer": [{"reference": f"Practitioner/{practitioner_id}"}],
            **content,
        }
        if data.encounter_id:
            resource["encounter"] = {"reference": f"Encounter/{data.encounter_id}"}
        results.append((identifier, resource))

    if data.heart_rate is not None:
        add(
            "heart_rate",
            "heart-rate",
            [("8867-4", "Heart rate")],
            valueQuantity=_quantity(data.heart_rate, "次/分", "/min"),
        )
    if data.systolic is not None and data.diastolic is not None:
        add(
            "blood_pressure",
            "bloodPressure",
            [("85354-9", "Blood pressure panel with all children optional")],
            # 收縮壓和舒張壓是同一次量測，放在同一筆的 component
            component=[
                _bp_component(_SYSTOLIC, "Systolic blood pressure", data.systolic),
                _bp_component(_DIASTOLIC, "Diastolic blood pressure", data.diastolic),
            ],
        )
    if data.temperature is not None:
        add(
            "temperature",
            "body-temperature",
            [("8310-5", "Body temperature")],
            valueQuantity=_quantity(data.temperature, "°C", "Cel"),
        )
    if data.spo2 is not None:
        add(
            "spo2",
            "pulse-oximetry",
            # TW Core 要求血氧同時帶這兩個代碼
            [
                ("2708-6", "Oxygen saturation in Arterial blood"),
                ("59408-5", "Oxygen saturation in Arterial blood by Pulse oximetry"),
            ],
            valueQuantity=_quantity(data.spo2, "%", "%"),
        )
    return results


def to_observation_out(resource: dict[str, Any]) -> ObservationOut | None:
    observation = Observation.model_validate(resource)
    codings = observation.code.coding or []
    kind = next(
        (_KIND_BY_CODE[c.code] for c in codings if c.system == _LOINC and c.code in _KIND_BY_CODE),
        None,
    )
    if (
        kind is None
        or observation.id is None
        or observation.effectiveDateTime is None
        or observation.status == "entered-in-error"
    ):
        return None

    value = systolic = diastolic = None
    if kind == "blood_pressure":
        components = {
            c.code: component.valueQuantity
            for component in observation.component or []
            for c in component.code.coding or []
        }
        high, low = components.get(_SYSTOLIC), components.get(_DIASTOLIC)
        if high is None or low is None or high.value is None or low.value is None:
            return None
        systolic, diastolic, unit = float(high.value), float(low.value), high.unit or "mmHg"
    else:
        quantity = observation.valueQuantity
        if quantity is None or quantity.value is None:
            return None
        value, unit = float(quantity.value), quantity.unit or ""

    performer_id = None
    if observation.performer and observation.performer[0].reference:
        performer_id = observation.performer[0].reference.removeprefix("Practitioner/")

    encounter_id = None
    if observation.encounter and observation.encounter.reference:
        encounter_id = observation.encounter.reference.removeprefix("Encounter/")

    return ObservationOut(
        id=observation.id,
        kind=kind,
        effective=observation.effectiveDateTime.isoformat(),
        unit=unit,
        value=value,
        systolic=systolic,
        diastolic=diastolic,
        performer_id=performer_id,
        encounter_id=encounter_id,
    )


def same_content(saved: list[dict[str, Any]], sent: list[dict[str, Any]]) -> bool:
    """已存的資料和這次送出的內容是否相同（項目、時間、數值、量測者、訪視）"""
    return _contents(saved) == _contents(sent)


def _contents(resources: list[dict[str, Any]]) -> dict[VitalKind, dict[str, Any]]:
    contents: dict[VitalKind, dict[str, Any]] = {}
    for resource in resources:
        # 還沒寫入的資料沒有 id，補一個假的，比對時也會排除
        output = to_observation_out({"id": "new", **resource})
        if output is not None:
            contents[output.kind] = output.model_dump(exclude={"id"})
    return contents


def _loinc(code: str, display: str) -> dict[str, str]:
    return {"system": _LOINC, "code": code, "display": display}


def _quantity(value: float, unit: str, code: str) -> dict[str, Any]:
    return {"value": value, "unit": unit, "system": _UCUM, "code": code}


def _bp_component(code: str, display: str, value: int) -> dict[str, Any]:
    return {
        "code": {"coding": [_loinc(code, display)]},
        "valueQuantity": _quantity(value, "mmHg", "mm[Hg]"),
    }
