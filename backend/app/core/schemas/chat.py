from typing import Any

from pydantic import BaseModel


class ChatVraag(BaseModel):
    """Inkomende chatvraag. API en MCP geven dit ongewijzigd door aan de Core-service."""

    vraag: str
    klant_id: int | None = None
    sessie_id: str


class ChatAntwoord(BaseModel):
    """Resultaat van de chat-agent-pipeline. API en MCP geven dit ongewijzigd door."""

    tekst: str
    tabel: list[dict[str, Any]] | None = None
    grafiek: dict[str, Any] | None = None
    sql: str | None = None
    contactmoment_id: int | None = None
