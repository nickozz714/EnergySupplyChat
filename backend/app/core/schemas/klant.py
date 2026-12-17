from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.core.models import AansluitingType, ContractStatus, FactuurStatus


class KlantSamenvatting(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    naam: str
    kvk_nummer: str | None
    adres: str | None
    aangemaakt_op: datetime | None


class MetingenSamenvatting(BaseModel):
    aantal_metingen: int
    eenheid: str
    eerste_meting: datetime | None
    laatste_meting: datetime | None
    totaal_verbruik: Decimal


class AansluitingOverzicht(BaseModel):
    id: int
    ean_code: str
    type: AansluitingType
    capaciteit: Decimal | None
    adres: str | None
    metingen_samenvatting: MetingenSamenvatting


class ContractOverzicht(BaseModel):
    id: int
    contractnummer: str
    startdatum: date
    einddatum: date | None
    status: ContractStatus
    aansluitingen: list[AansluitingOverzicht]


class AccountOverzicht(BaseModel):
    id: int
    naam: str
    kostenplaats: str | None
    adres: str | None
    contracten: list[ContractOverzicht]


class FactuurOverzicht(BaseModel):
    id: int
    factuurnummer: str
    bedrag: Decimal
    datum: date
    status: FactuurStatus
    contract_id: int | None


class ContactmomentOverzicht(BaseModel):
    id: int
    samenvatting: str | None
    aangemaakt_op: datetime | None
    aantal_berichten: int


class KlantOverzicht(BaseModel):
    id: int
    naam: str
    kvk_nummer: str | None
    adres: str | None
    aangemaakt_op: datetime | None
    accounts: list[AccountOverzicht]
    facturen: list[FactuurOverzicht]
    contactmomenten: list[ContactmomentOverzicht]
