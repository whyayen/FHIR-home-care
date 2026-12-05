from datetime import date
from typing import Annotated, Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status

from app.auth import require_role
from app.etag import etag, require_match, update_if_unchanged
from app.fhir.client import FhirError
from app.fhir.mappers.patient import (
    MRN_SYSTEM,
    NATIONAL_ID_SYSTEM,
    apply_patient_update,
    to_fhir_patient,
    to_patient_out,
)
from app.fhir.mappers.practitioner import ALL_ROLES
from app.fhir.search import token
from app.lifespan import FhirClientDep
from app.schemas.patient import PatientCreate, PatientOut, PatientUpdate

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
async def read_patient(patient_id: str, fhir: FhirClientDep, response: Response) -> PatientOut:
    patient = to_patient_out(await fhir.read("Patient", patient_id))
    response.headers["ETag"] = etag(patient.version)
    return patient


@router.put("/{patient_id}")
async def update_patient(
    patient_id: str,
    data: PatientUpdate,
    fhir: FhirClientDep,
    response: Response,
    if_match: Annotated[str | None, Header()] = None,
) -> PatientOut:
    current = await fhir.read("Patient", patient_id)
    before = to_patient_out(current)
    require_match(if_match, before.version)

    resource = apply_patient_update(current, data)
    errors = await fhir.validate("Patient", resource)
    if errors:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"TW Core 驗證失敗：{'；'.join(errors)}"
        )

    # 和新增時一樣，先查再寫不是原子操作
    if data.national_id and data.national_id != before.national_id:
        bundle = await fhir.search(
            "Patient", {"identifier": token(NATIONAL_ID_SYSTEM, data.national_id)}
        )
        if any(entry["resource"]["id"] != patient_id for entry in bundle.get("entry", [])):
            raise HTTPException(status.HTTP_409_CONFLICT, "身分證字號已存在")

    # 上面比對版本後仍可能有人搶先寫入，由 HAPI 用 If-Match 做最後把關
    saved = await update_if_unchanged(fhir, "Patient", patient_id, resource, before.version)

    patient = to_patient_out(saved)
    response.headers["ETag"] = etag(patient.version)
    return patient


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
