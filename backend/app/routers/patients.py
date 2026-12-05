from datetime import date
from typing import Annotated, Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import require_role
from app.fhir.client import FhirError
from app.fhir.mappers.patient import (
    MRN_SYSTEM,
    NATIONAL_ID_SYSTEM,
    to_fhir_patient,
    to_patient_out,
)
from app.fhir.mappers.practitioner import ALL_ROLES
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.schemas.patient import PatientCreate, PatientOut

router = APIRouter(
    prefix="/patients", tags=["patients"], dependencies=[Depends(require_role(*ALL_ROLES))]
)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_patient(data: PatientCreate, fhir: FhirClientDep) -> PatientOut:
    resource = to_fhir_patient(data)

    errors = await fhir.validate("Patient", resource)
    if errors:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"TW Core 驗證失敗：{'；'.join(errors)}"
        )

    if data.national_id:
        bundle = await fhir.search(
            "Patient", {"identifier": token(NATIONAL_ID_SYSTEM, data.national_id)}
        )
        if bundle.get("entry"):
            raise HTTPException(status.HTTP_409_CONFLICT, "身分證字號已存在")

    duplicated_mrn = HTTPException(status.HTTP_409_CONFLICT, "病歷號已存在")
    try:
        result = await fhir.create(
            "Patient",
            resource,
            if_none_exist=urlencode({"identifier": token(MRN_SYSTEM, data.mrn)}),
        )
    except FhirError as exc:
        # 409：同一條件的並發新增，只有一個請求能成功
        # 412：符合條件的資料不只一筆
        if exc.status_code in (status.HTTP_409_CONFLICT, status.HTTP_412_PRECONDITION_FAILED):
            raise duplicated_mrn from exc
        raise

    if not result.created:
        raise duplicated_mrn
    return to_patient_out(result.resource)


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
