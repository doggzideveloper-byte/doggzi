import re
import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class AddressIn(BaseModel):
    label: str | None = Field(default=None, max_length=40)
    line1: str = Field(min_length=1, max_length=120)
    line2: str | None = Field(default=None, max_length=120)
    landmark: str | None = Field(default=None, max_length=120)
    city: str = Field(min_length=1, max_length=60)
    pincode: str
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    is_default: bool = False

    @field_validator("pincode")
    @classmethod
    def _pin(cls, v: str) -> str:
        if not re.fullmatch(r"\d{6}", v):
            raise ValueError("6-digit pincode")
        return v


class AddressOut(BaseModel):
    id: uuid.UUID
    label: str | None
    line1: str
    line2: str | None
    landmark: str | None
    city: str
    pincode: str
    lat: float | None
    lng: float | None
    is_default: bool
    created_at: datetime
