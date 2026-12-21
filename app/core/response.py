from typing import Any

from pydantic import BaseModel, Field


class ErrorRest(BaseModel):
    codigo: int
    mensaje: str
    campo: str | None = None


class ResponseRest(BaseModel):
    data: list[Any] = Field(default_factory=list)
    errors: list[ErrorRest] = Field(default_factory=list)
