from decimal import Decimal

from app.core.db import SessionLocal
from app.core.models import AansluitingType
from app.core.repository import klant_repository
from app.core.schemas.klant import (
    AansluitingOverzicht,
    AccountOverzicht,
    ContactmomentOverzicht,
    ContractOverzicht,
    FactuurOverzicht,
    KlantOverzicht,
    KlantSamenvatting,
    MetingenSamenvatting,
)

EENHEID_PER_TYPE = {
    AansluitingType.elektriciteit: "kWh",
    AansluitingType.gas: "m3",
}


def list_klanten() -> list[KlantSamenvatting]:
    with SessionLocal() as session:
        klanten = klant_repository.get_klanten(session)
        return [KlantSamenvatting.model_validate(klant) for klant in klanten]


def get_klant_overzicht(klant_id: int) -> KlantOverzicht | None:
    with SessionLocal() as session:
        klant = klant_repository.get_klant_met_details(session, klant_id)
        if klant is None:
            return None

        aansluiting_ids = [
            aansluiting.id
            for account in klant.accounts
            for contract in account.contracten
            for aansluiting in contract.aansluitingen
        ]
        samenvattingen = klant_repository.get_metingen_samenvatting_per_aansluiting(
            session, aansluiting_ids
        )

        return KlantOverzicht(
            id=klant.id,
            naam=klant.naam,
            kvk_nummer=klant.kvk_nummer,
            adres=klant.adres,
            aangemaakt_op=klant.aangemaakt_op,
            accounts=[
                AccountOverzicht(
                    id=account.id,
                    naam=account.naam,
                    kostenplaats=account.kostenplaats,
                    adres=account.adres,
                    contracten=[
                        ContractOverzicht(
                            id=contract.id,
                            contractnummer=contract.contractnummer,
                            startdatum=contract.startdatum,
                            einddatum=contract.einddatum,
                            status=contract.status,
                            aansluitingen=[
                                AansluitingOverzicht(
                                    id=aansluiting.id,
                                    ean_code=aansluiting.ean_code,
                                    type=aansluiting.type,
                                    capaciteit=aansluiting.capaciteit,
                                    adres=aansluiting.adres,
                                    metingen_samenvatting=_bouw_metingen_samenvatting(
                                        aansluiting.type,
                                        samenvattingen.get(aansluiting.id),
                                    ),
                                )
                                for aansluiting in contract.aansluitingen
                            ],
                        )
                        for contract in account.contracten
                    ],
                )
                for account in klant.accounts
            ],
            facturen=[
                FactuurOverzicht(
                    id=factuur.id,
                    factuurnummer=factuur.factuurnummer,
                    bedrag=factuur.bedrag,
                    datum=factuur.datum,
                    status=factuur.status,
                    contract_id=factuur.contract_id,
                )
                for factuur in klant.facturen
            ],
            contactmomenten=[
                ContactmomentOverzicht(
                    id=contactmoment.id,
                    samenvatting=contactmoment.samenvatting,
                    aangemaakt_op=contactmoment.aangemaakt_op,
                    aantal_berichten=len(contactmoment.berichten),
                )
                for contactmoment in klant.contactmomenten
            ],
        )


def _bouw_metingen_samenvatting(
    type_: AansluitingType, rij: tuple | None
) -> MetingenSamenvatting:
    if rij is None:
        return MetingenSamenvatting(
            aantal_metingen=0,
            eenheid=EENHEID_PER_TYPE[type_],
            eerste_meting=None,
            laatste_meting=None,
            totaal_verbruik=Decimal("0"),
        )

    aantal, eerste, laatste, totaal = rij
    return MetingenSamenvatting(
        aantal_metingen=aantal,
        eenheid=EENHEID_PER_TYPE[type_],
        eerste_meting=eerste,
        laatste_meting=laatste,
        totaal_verbruik=totaal if totaal is not None else Decimal("0"),
    )
