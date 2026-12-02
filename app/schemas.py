"""Esquemas de entrada/salida (Pydantic v2)."""
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Email = Annotated[EmailStr, Field(max_length=254)]


def _must_consent(v: bool) -> bool:
    if v is not True:
        raise ValueError("Necesitamos tu consentimiento para guardar tus datos; sin él no podemos registrarte.")
    return v


class LeadIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: Name
    email: Email
    consent: bool
    # Honeypot: campo oculto en el formulario. Un humano lo deja vacío.
    website: str | None = Field(default=None, max_length=200)
    # Origen del lead (p. ej. "landing-hero"). Solo caracteres seguros.
    source: str | None = Field(default=None, pattern=r"^[a-z0-9_-]{1,50}$")

    _consent = field_validator("consent")(_must_consent)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()


class SignupIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: Email
    password: str = Field(min_length=8, max_length=72)
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    consent: bool

    _consent = field_validator("consent")(_must_consent)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.lower()


class MessageOut(BaseModel):
    ok: bool = True
    message: str
