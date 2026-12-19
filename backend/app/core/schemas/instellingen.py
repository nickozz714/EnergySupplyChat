from typing import Any

from pydantic import BaseModel, ConfigDict


class AgentInstructieSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    instructie: str


class AgentInstructieInvoer(BaseModel):
    instructie: str


class VoorbeeldVraagSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vraag: str
    voorbeeld_sql: str


class VoorbeeldVraagInvoer(BaseModel):
    vraag: str
    voorbeeld_sql: str


class VoorbeeldVraagTestResultaat(BaseModel):
    kolommen: list[str]
    rijen: list[dict[str, Any]]


class KolomMetadataSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kolomnaam: str
    doel: str | None
    relaties: str | None


class TabelMetadataSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tabelnaam: str
    doel: str | None
    kolommen: list[KolomMetadataSchema]
