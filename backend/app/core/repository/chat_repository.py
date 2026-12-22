from sqlalchemy import text
from sqlalchemy.orm import Session, selectinload

from app.core.db import ReadOnlySessionLocal
from app.core.models import (
    Sender,
    AgentInstruction,
    Interaction,
    InteractionMessage,
    ColumnMetadata,
    TableMetadata,
    ExampleQuestion,
)


def get_table_metadata(session: Session) -> list[TableMetadata]:
    return session.query(TableMetadata).order_by(TableMetadata.table_name).all()


def get_column_metadata_for_tables(session: Session, table_names: list[str]) -> list[ColumnMetadata]:
    if not table_names:
        return []
    return (
        session.query(ColumnMetadata)
        .options(selectinload(ColumnMetadata.table))
        .join(TableMetadata)
        .filter(TableMetadata.table_name.in_(table_names))
        .order_by(TableMetadata.table_name, ColumnMetadata.id)
        .all()
    )


def get_example_questions(session: Session, limit: int = 10) -> list[ExampleQuestion]:
    return session.query(ExampleQuestion).order_by(ExampleQuestion.id).limit(limit).all()


def get_active_agent_instruction(session: Session) -> AgentInstruction | None:
    return (
        session.query(AgentInstruction)
        .filter(AgentInstruction.active.is_(True))
        .order_by(AgentInstruction.id.desc())
        .first()
    )


def execute_safe_select(sql: str) -> tuple[list[str], list[tuple]]:
    """Voert een reeds door de SQL-veiligheidscontrole goedgekeurde SELECT uit.

    Gebruikt een eigen, niet-pooled read-only sessie (zie app.core.db) zodat
    elke uitvoering hard op databaseniveau read-only is, los van de
    gebruikersrechten en los van de sessies die de rest van de app gebruikt.
    """
    with ReadOnlySessionLocal() as session:
        resultaat = session.execute(text(sql))
        kolommen = list(resultaat.keys())
        rijen = [tuple(rij) for rij in resultaat.fetchall()]
        return kolommen, rijen


def get_interaction_by_session(session: Session, session_id: str) -> Interaction | None:
    return (
        session.query(Interaction)
        .options(selectinload(Interaction.messages))
        .filter(Interaction.session_id == session_id)
        .one_or_none()
    )


def create_interaction(session: Session, session_id: str, customer_id: int | None) -> Interaction:
    interaction = Interaction(session_id=session_id, customer_id=customer_id)
    session.add(interaction)
    session.flush()
    return interaction


def add_message(
    session: Session, interaction: Interaction, sender: Sender, text: str
) -> InteractionMessage:
    message = InteractionMessage(interaction_id=interaction.id, sender=sender, text=text)
    session.add(message)
    session.flush()
    return message


def update_summary(session: Session, interaction: Interaction, summary: str) -> None:
    interaction.summary = summary
    session.flush()
