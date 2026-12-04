from typing import Literal

from pydantic import BaseModel

Gender = Literal["male", "female", "other", "unknown"]


class PatientOut(BaseModel):
    id: str
    mrn: str | None = None
    national_id: str | None = None
    name: str
    gender: Gender | None = None
    birth_date: str | None = None


class PatientCreate(BaseModel):
    mrn: str
    national_id: str | None = None
    name: str
    gender: Gender | None = None
    birth_date: str | None = None
