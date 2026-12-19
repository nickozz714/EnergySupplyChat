from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.core.models import AansluitingType, ContractStatus, ContractType, FactuurStatus, KlantSector


class KlantSamenvatting(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    naam: str
    kvk_nummer: str | None
    adres: str | None
    plaats: str | None
    provincie: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    aangemaakt_op: datetime | None
    sector: KlantSector


class MetingenSamenvatting(BaseModel):
    aantal_metingen: int
    eenheid: str
    eerste_meting: datetime | None
    laatste_meting: datetime | None
    totaal_verbruik: Decimal


class MetingOverzicht(BaseModel):
    tijdstip: datetime | None
    waarde: Decimal
    eenheid: str
    richting: str


class AansluitingOverzicht(BaseModel):
    id: int
    ean_code: str
    type: AansluitingType
    capaciteit: Decimal | None
    adres: str | None
    heeft_zonnepanelen: bool
    heeft_thuisbatterij: bool
    metingen_samenvatting: MetingenSamenvatting


class ContractOverzicht(BaseModel):
    id: int
    contractnummer: str
    type: ContractType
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
    periode_van: date
    periode_tot: date
    datum: date
    status: FactuurStatus
    contract_id: int | None


class ContactmomentOverzicht(BaseModel):
    id: int
    samenvatting: str | None
    aangemaakt_op: datetime | None
    aantal_berichten: int


class ContactmomentBerichtOverzicht(BaseModel):
    afzender: str
    tekst: str
    tijdstip: datetime | None


class KlantOverzicht(BaseModel):
    id: int
    naam: str
    kvk_nummer: str | None
    adres: str | None
    plaats: str | None
    provincie: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    aangemaakt_op: datetime | None
    sector: KlantSector
    accounts: list[AccountOverzicht]
    facturen: list[FactuurOverzicht]
    contactmomenten: list[ContactmomentOverzicht]
