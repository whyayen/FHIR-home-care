from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, StringConstraints

VisitReason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class EncounterCreate(BaseModel):
    """排一次居家訪視"""

    # 和量測一樣，重送時沿用同一個 id 避免重複建立
    request_id: UUID
    # 預計訪視時間，必須帶時區
    scheduled: AwareDatetime
    reason: VisitReason


class EncounterStatusUpdate(BaseModel):
    status: Literal["in-progress", "finished", "cancelled"]


class EncounterOut(BaseModel):
    id: str
    # 其他系統寫入的資料可能有別的狀態，所以不限定
    status: str
    # planned 時是預計時間，開始後改為實際開始時間
    start: str | None = None
    end: str | None = None
    reason: str | None = None
    # 執行訪視的人，開始後才有
    practitioner_id: str | None = None
    version: str
