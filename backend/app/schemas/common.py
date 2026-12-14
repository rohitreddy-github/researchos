from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class Schema(BaseModel):
    """Base for responses built from database rows."""

    model_config = ConfigDict(from_attributes=True)


class Page[T](BaseModel):
    items: list[T]
    total: int


class Message(BaseModel):
    message: str


def _text(limit: int) -> StringConstraints:
    return StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)


ShortText = Annotated[str, _text(255)]
Title = Annotated[str, _text(500)]
Query = Annotated[str, _text(500)]
Question = Annotated[str, _text(4000)]


def optional_text(limit: int) -> StringConstraints:
    return StringConstraints(strip_whitespace=True, max_length=limit)
