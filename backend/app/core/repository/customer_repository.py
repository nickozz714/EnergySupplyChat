from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.models import (
    Account,
    Connection,
    Interaction,
    InteractionMessage,
    Contract,
    Customer,
    Reading,
    ReadingDirection,
)


def get_customers(session: Session, name: str | None = None) -> list[Customer]:
    query = session.query(Customer)
    if name:
        query = query.filter(Customer.name.ilike(f"%{name}%"))
    return query.order_by(Customer.name).all()


def get_customer_with_details(session: Session, customer_id: int) -> Customer | None:
    return (
        session.query(Customer)
        .options(
            selectinload(Customer.accounts)
            .selectinload(Account.contracts)
            .selectinload(Contract.connections),
            selectinload(Customer.invoices),
            selectinload(Customer.interactions),
        )
        .filter(Customer.id == customer_id)
        .first()
    )


def get_reading_summary_per_connection(
    session: Session, connection_ids: list[int]
) -> dict[int, tuple[int, object, object, object]]:
    """Samenvatting van het verbruik (direction 'consumption') per aansluiting."""
    if not connection_ids:
        return {}

    rijen = (
        session.query(
            Reading.connection_id,
            func.count(Reading.id),
            func.min(Reading.timestamp),
            func.max(Reading.timestamp),
            func.sum(Reading.value),
        )
        .filter(
            Reading.connection_id.in_(connection_ids),
            Reading.direction == ReadingDirection.consumption,
        )
        .group_by(Reading.connection_id)
        .all()
    )
    return {
        connection_id: (aantal, eerste, laatste, totaal)
        for connection_id, aantal, eerste, laatste, totaal in rijen
    }


def get_connection_for_customer(session: Session, customer_id: int, connection_id: int) -> Connection | None:
    """Haalt een aansluiting alleen op als die daadwerkelijk bij deze klant hoort."""
    return (
        session.query(Connection)
        .join(Contract, Connection.contract_id == Contract.id)
        .join(Account, Contract.account_id == Account.id)
        .filter(Account.customer_id == customer_id, Connection.id == connection_id)
        .first()
    )


def get_readings_for_connection(session: Session, connection_id: int, limit: int = 24) -> list[Reading]:
    """Laatste `limit` verbruiksmetingen, chronologisch (oudste eerst)."""
    recentste = (
        session.query(Reading)
        .filter(Reading.connection_id == connection_id, Reading.direction == ReadingDirection.consumption)
        .order_by(Reading.timestamp.desc())
        .limit(limit)
        .all()
    )
    return list(reversed(recentste))


def get_interaction_for_customer(session: Session, customer_id: int, interaction_id: int) -> Interaction | None:
    """Haalt een contactmoment alleen op als het daadwerkelijk bij deze klant hoort."""
    return (
        session.query(Interaction)
        .filter(Interaction.id == interaction_id, Interaction.customer_id == customer_id)
        .first()
    )


def get_messages_for_interaction(session: Session, interaction_id: int) -> list[InteractionMessage]:
    return (
        session.query(InteractionMessage)
        .filter(InteractionMessage.interaction_id == interaction_id)
        .order_by(InteractionMessage.timestamp)
        .all()
    )
