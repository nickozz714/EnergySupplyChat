from decimal import Decimal

from app.core.db import SessionLocal
from app.core.models import ConnectionType
from app.core.repository import customer_repository
from app.core.schemas.customer import (
    ConnectionOverview,
    AccountOverview,
    InteractionMessageOverview,
    InteractionOverview,
    ContractOverview,
    InvoiceOverview,
    CustomerOverview,
    CustomerSummary,
    ReadingSummary,
    ReadingOverview,
)

UNIT_PER_TYPE = {
    ConnectionType.electricity: "kWh",
    ConnectionType.gas: "m3",
}


def list_customers(name: str | None = None) -> list[CustomerSummary]:
    with SessionLocal() as session:
        customers = customer_repository.get_customers(session, name=name)
        return [CustomerSummary.model_validate(customer) for customer in customers]


def get_customer_overview(customer_id: int) -> CustomerOverview | None:
    with SessionLocal() as session:
        customer = customer_repository.get_customer_with_details(session, customer_id)
        if customer is None:
            return None

        connection_ids = [
            connection.id
            for account in customer.accounts
            for contract in account.contracts
            for connection in contract.connections
        ]
        summaries = customer_repository.get_reading_summary_per_connection(
            session, connection_ids
        )

        return CustomerOverview(
            id=customer.id,
            name=customer.name,
            chamber_of_commerce_number=customer.chamber_of_commerce_number,
            address=customer.address,
            city=customer.city,
            province=customer.province,
            latitude=customer.latitude,
            longitude=customer.longitude,
            created_at=customer.created_at,
            sector=customer.sector,
            accounts=[
                AccountOverview(
                    id=account.id,
                    name=account.name,
                    cost_center=account.cost_center,
                    address=account.address,
                    contracts=[
                        ContractOverview(
                            id=contract.id,
                            contract_number=contract.contract_number,
                            type=contract.type,
                            start_date=contract.start_date,
                            end_date=contract.end_date,
                            status=contract.status,
                            connections=[
                                ConnectionOverview(
                                    id=connection.id,
                                    ean_code=connection.ean_code,
                                    type=connection.type,
                                    capacity=connection.capacity,
                                    address=connection.address,
                                    has_solar_panels=connection.has_solar_panels,
                                    has_home_battery=connection.has_home_battery,
                                    reading_summary=_build_reading_summary(
                                        connection.type,
                                        summaries.get(connection.id),
                                    ),
                                )
                                for connection in contract.connections
                            ],
                        )
                        for contract in account.contracts
                    ],
                )
                for account in customer.accounts
            ],
            invoices=[
                InvoiceOverview(
                    id=invoice.id,
                    invoice_number=invoice.invoice_number,
                    amount=invoice.amount,
                    period_from=invoice.period_from,
                    period_to=invoice.period_to,
                    date=invoice.date,
                    status=invoice.status,
                    contract_id=invoice.contract_id,
                )
                for invoice in customer.invoices
            ],
            interactions=[
                InteractionOverview(
                    id=interaction.id,
                    summary=interaction.summary,
                    created_at=interaction.created_at,
                    message_count=len(interaction.messages),
                )
                for interaction in customer.interactions
            ],
        )


def get_readings_for_connection(customer_id: int, connection_id: int) -> list[ReadingOverview] | None:
    with SessionLocal() as session:
        connection = customer_repository.get_connection_for_customer(session, customer_id, connection_id)
        if connection is None:
            return None
        unit = UNIT_PER_TYPE[connection.type]
        readings = customer_repository.get_readings_for_connection(session, connection_id)
        return [
            ReadingOverview(
                timestamp=reading.timestamp, value=reading.value, unit=unit,
                direction=reading.direction.value,
            )
            for reading in readings
        ]


def get_interaction_messages(
    customer_id: int, interaction_id: int
) -> list[InteractionMessageOverview] | None:
    with SessionLocal() as session:
        interaction = customer_repository.get_interaction_for_customer(session, customer_id, interaction_id)
        if interaction is None:
            return None
        messages = customer_repository.get_messages_for_interaction(session, interaction_id)
        return [
            InteractionMessageOverview(
                sender=message.sender.value,
                text=message.text,
                timestamp=message.timestamp,
            )
            for message in messages
        ]


def _build_reading_summary(
    type_: ConnectionType, rij: tuple | None
) -> ReadingSummary:
    if rij is None:
        return ReadingSummary(
            reading_count=0,
            unit=UNIT_PER_TYPE[type_],
            first_reading=None,
            last_reading=None,
            total_consumption=Decimal("0"),
        )

    aantal, eerste, laatste, totaal = rij
    return ReadingSummary(
        reading_count=aantal,
        unit=UNIT_PER_TYPE[type_],
        first_reading=eerste,
        last_reading=laatste,
        total_consumption=totaal if totaal is not None else Decimal("0"),
    )
