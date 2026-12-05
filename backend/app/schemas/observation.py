from datetime import UTC, datetime, timedelta
from typing import Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, field_validator, model_validator

VitalKind = Literal["heart_rate", "blood_pressure", "temperature", "spo2"]


class VitalsCreate(BaseModel):
    """一次量測表單，各項目選填。數值範圍只用來擋明顯的輸入錯誤"""

    # 前端產生的識別碼，重送同一份表單時沿用，idempotency，避免網路連線不穩重送的問題
    request_id: UUID
    # 在訪視中量測時帶上
    encounter_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9\-.]{1,64}$")
    # 必須帶時區
    effective: AwareDatetime
    heart_rate: int | None = Field(default=None, ge=20, le=300)
    systolic: int | None = Field(default=None, ge=50, le=300)
    diastolic: int | None = Field(default=None, ge=20, le=200)
    temperature: float | None = Field(default=None, ge=30, le=45)
    spo2: int | None = Field(default=None, ge=50, le=100)

    @field_validator("effective")
    @classmethod
    def not_in_future(cls, value: datetime) -> datetime:
        # 容許使用者裝置的時鐘有些誤差
        if value > datetime.now(UTC) + timedelta(minutes=5):
            raise ValueError("量測時間不能晚於現在")
        return value

    @model_validator(mode="after")
    def check_values(self) -> Self:
        if (self.systolic is None) != (self.diastolic is None):
            raise ValueError("收縮壓和舒張壓要一起填")
        if self.systolic is not None and self.diastolic is not None:
            if self.systolic <= self.diastolic:
                raise ValueError("收縮壓必須大於舒張壓")
        values = (self.heart_rate, self.systolic, self.temperature, self.spo2)
        if all(v is None for v in values):
            raise ValueError("至少要填一個量測項目")
        return self


class ObservationOut(BaseModel):
    id: str
    kind: VitalKind
    effective: str
    unit: str
    # 血壓用 systolic 和 diastolic，其他項目用 value
    value: float | None = None
    systolic: float | None = None
    diastolic: float | None = None
    performer_id: str | None = None
    encounter_id: str | None = None
