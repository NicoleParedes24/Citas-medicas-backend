from typing import Any

from pydantic import BaseModel, Field


class ErrorRest(BaseModel):
    codigo: int
    mensaje: str
    campo: str | None = None


class ResponseRest(BaseModel):
    data: list[Any] = Field(default_factory=list)
    errors: list[ErrorRest] = Field(default_factory=list)


def success_response(data: Any) -> ResponseRest:
    return ResponseRest(data=data if isinstance(data, list) else [data])
