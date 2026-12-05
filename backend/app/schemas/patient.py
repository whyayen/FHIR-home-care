from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator

Gender = Literal["male", "female", "other", "unknown"]

Mrn = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9-]{1,32}$")]
NationalId = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z][12]\d{8}$")
]
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class PatientOut(BaseModel):
    id: str
    mrn: str | None = None
    national_id: str | None = None
    name: str
    gender: Gender | None = None
    birth_date: str | None = None
    # FHIR 的 meta.versionId，更新時放在 If-Match
    version: str


class PatientUpdate(BaseModel):
    """可以修改的欄位。整份取代：沒帶 national_id 代表移除"""

    national_id: NationalId | None = None
    name: PersonName
    gender: Gender
    birth_date: date

    @field_validator("birth_date")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("出生日期不能晚於今天")
        return value


class PatientCreate(PatientUpdate):
    # 病歷號建立後不能修改
    mrn: Mrn
