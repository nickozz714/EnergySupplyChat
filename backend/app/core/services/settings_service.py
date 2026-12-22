"""Settings service (Core/Services), zie ARCHITECTUUR.md.

Beheert de actieve AgentInstruction en de ExampleQuestion-rijen die de
chat-agent-pipeline (chat_agent_service) gebruikt, en geeft read-only inzage
in de TableMetadata/ColumnMetadata die diezelfde pipeline gebruikt om tabellen
te kiezen. Werkt rechtstreeks via de Repository, zodat zowel de API- als de
MCP-laag dezelfde functies kunnen aanroepen: een wijziging is meteen zichtbaar
voor de eerstvolgende aanroep van chat_agent_service, want die haalt de
actieve instructie en de voorbeeldvragen telkens opnieuw uit de database op
(geen caching).
"""
import json

from app.core.components.sql_safety import UnsafeQueryError, validate_select_query
from app.core.db import SessionLocal
from app.core.repository import chat_repository, settings_repository
from app.core.schemas.settings import (
    AgentInstructionSchema,
    TableMetadataSchema,
    ExampleQuestionSchema,
    ExampleQuestionTestResult,
)


class EmptyInstructionError(ValueError):
    """Gegooid als een lege of alleen-witruimte AgentInstruction wordt opgeslagen."""


def get_agent_instruction() -> AgentInstructionSchema | None:
    with SessionLocal() as session:
        instruction = settings_repository.get_active_agent_instruction(session)
        return AgentInstructionSchema.model_validate(instruction) if instruction else None


def update_agent_instruction(instruction: str) -> AgentInstructionSchema:
    tekst = instruction.strip() if instruction else ""
    if not tekst:
        raise EmptyInstructionError("De agentinstructie mag niet leeg zijn.")

    with SessionLocal() as session:
        bijgewerkt = settings_repository.set_agent_instruction(session, tekst)
        session.commit()
        session.refresh(bijgewerkt)
        return AgentInstructionSchema.model_validate(bijgewerkt)


def get_example_questions() -> list[ExampleQuestionSchema]:
    with SessionLocal() as session:
        vragen = settings_repository.get_example_questions(session)
        return [ExampleQuestionSchema.model_validate(vraag) for vraag in vragen]


def add_example_question(question: str, example_sql: str) -> ExampleQuestionSchema:
    with SessionLocal() as session:
        nieuwe = settings_repository.create_example_question(session, question, example_sql)
        session.commit()
        session.refresh(nieuwe)
        return ExampleQuestionSchema.model_validate(nieuwe)


def update_example_question(
    example_question_id: int, question: str, example_sql: str
) -> ExampleQuestionSchema | None:
    with SessionLocal() as session:
        bijgewerkt = settings_repository.update_example_question(
            session, example_question_id, question, example_sql
        )
        if bijgewerkt is None:
            return None
        session.commit()
        session.refresh(bijgewerkt)
        return ExampleQuestionSchema.model_validate(bijgewerkt)


def delete_example_question(example_question_id: int) -> bool:
    with SessionLocal() as session:
        verwijderd = settings_repository.delete_example_question(session, example_question_id)
        session.commit()
        return verwijderd


def test_example_question(example_question_id: int) -> ExampleQuestionTestResult | None:
    """Voert de opgeslagen SQL van een voorbeeldvraag uit via hetzelfde
    veiligheids- en read-only pad als de chat-agent, zodat een medewerker een
    voorbeeldvraag kan verifiëren zonder dat die ooit kan schrijven."""
    with SessionLocal() as session:
        example_question = settings_repository.get_example_question(session, example_question_id)
        if example_question is None:
            return None
        sql = example_question.example_sql

    safe_sql = validate_select_query(sql)
    kolomnamen, rijen = chat_repository.execute_safe_select(safe_sql)
    rijen_als_dicts = [dict(zip(kolomnamen, rij)) for rij in rijen]
    return ExampleQuestionTestResult(
        columns=kolomnamen,
        rows=json.loads(json.dumps(rijen_als_dicts, default=str, ensure_ascii=False)),
    )


def get_data_model() -> list[TableMetadataSchema]:
    with SessionLocal() as session:
        tabellen = settings_repository.get_all_table_metadata(session)
        return [TableMetadataSchema.model_validate(tabel) for tabel in tabellen]


__all__ = [
    "EmptyInstructionError",
    "UnsafeQueryError",
    "get_agent_instruction",
    "update_agent_instruction",
    "get_example_questions",
    "add_example_question",
    "update_example_question",
    "delete_example_question",
    "test_example_question",
    "get_data_model",
]
