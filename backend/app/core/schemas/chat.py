from typing import Any

from pydantic import BaseModel


class ChatAntwoord(BaseModel):
    """Resultaat van de chat-agent-pipeline. API en MCP geven dit ongewijzigd door."""

    tekst: str
    tabel: list[dict[str, Any]] | None = None
    grafiek: dict[str, Any] | None = None
    sql: str | None = None
