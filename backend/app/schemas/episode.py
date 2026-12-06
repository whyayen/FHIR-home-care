from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints, field_validator

# 只檢查 ICD-10-CM 的格式，例如 J18.9、L89.90
DiagnosisCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        pattern=r"^[A-Za-z]\d[0-9A-Za-z](\.[0-9A-Za-z]{1,4})?$",
    ),
]
DiagnosisName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class EpisodeCreate(BaseModel):
    """收案：開始一段居家照護，同時記錄收案診斷"""

    # 重送時沿用同一個 id 避免重複建立
    request_id: UUID
    start: date
    diagnosis_code: DiagnosisCode
    diagnosis_name: DiagnosisName

    @field_validator("start")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("收案日期不能晚於今天")
        return value


class EpisodeStatusUpdate(BaseModel):
    # 目前只支援結案
    status: Literal["finished"]


class EpisodeOut(BaseModel):
    id: str
    status: str
    start: str | None = None
    # 結案日期
    end: str | None = None
    diagnosis_code: str | None = None
    diagnosis_name: str | None = None
    # 收案的人
    practitioner_id: str | None = None
    version: str
