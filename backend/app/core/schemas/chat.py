from typing import Any

from pydantic import BaseModel


class ChatQuestion(BaseModel):
    """Inkomende chatvraag. API en MCP geven dit ongewijzigd door aan de Core-service."""

    question: str
    customer_id: int | None = None
    session_id: str


class ChatAnswer(BaseModel):
    """Resultaat van de chat-agent-pipeline. API en MCP geven dit ongewijzigd door."""

    text: str
    table: list[dict[str, Any]] | None = None
    chart: dict[str, Any] | None = None
    sql: str | None = None
    interaction_id: int | None = None
