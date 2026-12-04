from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.fhir.mappers.patient import to_patient_out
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
    identifier: str | None = None,
    name: str | None = None,
    family: str | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[PatientOut]:
    filters = {"identifier": identifier, "name": name, "family": family}

    params: dict[str, Any] = {}
    for key, value in filters.items():
        if value:
            params[key] = value
    params["_count"] = limit

    bundle = await fhir.search("Patient", params)
    entries = bundle.get("entry", [])

    return [to_patient_out(entry["resource"]) for entry in entries]
