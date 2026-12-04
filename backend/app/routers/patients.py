from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.fhir.mappers.patient import MRN_SYSTEM, NATIONAL_ID_SYSTEM, to_patient_out
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.schemas.patient import PatientOut

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/{patient_id}")
async def read_patient(patient_id: str, fhir: FhirClientDep) -> PatientOut:
    resource = await fhir.read("Patient", patient_id)
    return to_patient_out(resource)


@router.get("")
async def search_patients(
    fhir: FhirClientDep,
    mrn: str | None = None,
    national_id: str | None = None,
    name: str | None = None,
    family: str | None = None,
    birthdate: date | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[PatientOut]:
    filters = {"name": name, "family": family, "birthdate": birthdate}

    params: dict[str, Any] = {}
    for key, value in filters.items():
        if value:
            params[key] = value
    identifiers: list[str] = []
    if mrn:
        identifiers.append(token(MRN_SYSTEM, mrn))
    if national_id:
        identifiers.append(token(NATIONAL_ID_SYSTEM, national_id.upper()))

    if identifiers:
        # list 會送成多個 identifier 參數，FHIR 視為「且」
        params["identifier"] = identifiers

    params["_count"] = limit

    bundle = await fhir.search("Patient", params)
    entries = bundle.get("entry", [])

    return [to_patient_out(entry["resource"]) for entry in entries]
