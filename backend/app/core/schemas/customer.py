from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.core.models import ConnectionType, ContractStatus, ContractType, InvoiceStatus, CustomerSector


class CustomerSummary(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    chamber_of_commerce_number: str | None
    address: str | None
    city: str | None
    province: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    created_at: datetime | None
    sector: CustomerSector


class ReadingSummary(BaseModel):
    reading_count: int
    unit: str
    first_reading: datetime | None
    last_reading: datetime | None
    total_consumption: Decimal


class ReadingOverview(BaseModel):
    timestamp: datetime | None
    value: Decimal
    unit: str
    direction: str


class ConnectionOverview(BaseModel):
    id: int
    ean_code: str
    type: ConnectionType
    capacity: Decimal | None
    address: str | None
    has_solar_panels: bool
    has_home_battery: bool
    reading_summary: ReadingSummary


class ContractOverview(BaseModel):
    id: int
    contract_number: str
    type: ContractType
    start_date: date
    end_date: date | None
    status: ContractStatus
    connections: list[ConnectionOverview]


class AccountOverview(BaseModel):
    id: int
    name: str
    cost_center: str | None
    address: str | None
    contracts: list[ContractOverview]


class InvoiceOverview(BaseModel):
    id: int
    invoice_number: str
    amount: Decimal
    period_from: date
    period_to: date
    date: date
    status: InvoiceStatus
    contract_id: int | None


class InteractionOverview(BaseModel):
    id: int
    summary: str | None
    created_at: datetime | None
    message_count: int


class InteractionMessageOverview(BaseModel):
    sender: str
    text: str
    timestamp: datetime | None


class CustomerOverview(BaseModel):
    id: int
    name: str
    chamber_of_commerce_number: str | None
    address: str | None
    city: str | None
    province: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    created_at: datetime | None
    sector: CustomerSector
    accounts: list[AccountOverview]
    invoices: list[InvoiceOverview]
    interactions: list[InteractionOverview]
