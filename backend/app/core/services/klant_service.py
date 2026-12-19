from decimal import Decimal

from app.core.db import SessionLocal
from app.core.models import AansluitingType
from app.core.repository import klant_repository
from app.core.schemas.klant import (
    AansluitingOverzicht,
    AccountOverzicht,
    ContactmomentBerichtOverzicht,
    ContactmomentOverzicht,
    ContractOverzicht,
    FactuurOverzicht,
    KlantOverzicht,
    KlantSamenvatting,
    MetingenSamenvatting,
    MetingOverzicht,
)

EENHEID_PER_TYPE = {
    AansluitingType.elektriciteit: "kWh",
    AansluitingType.gas: "m3",
}


def list_klanten(naam: str | None = None) -> list[KlantSamenvatting]:
    with SessionLocal() as session:
        klanten = klant_repository.get_klanten(session, naam=naam)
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
            plaats=klant.plaats,
            provincie=klant.provincie,
            latitude=klant.latitude,
            longitude=klant.longitude,
            aangemaakt_op=klant.aangemaakt_op,
            sector=klant.sector,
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
                            type=contract.type,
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
                                    heeft_zonnepanelen=aansluiting.heeft_zonnepanelen,
                                    heeft_thuisbatterij=aansluiting.heeft_thuisbatterij,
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
                    periode_van=factuur.periode_van,
                    periode_tot=factuur.periode_tot,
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


def get_metingen_voor_aansluiting(klant_id: int, aansluiting_id: int) -> list[MetingOverzicht] | None:
    with SessionLocal() as session:
        aansluiting = klant_repository.get_aansluiting_voor_klant(session, klant_id, aansluiting_id)
        if aansluiting is None:
            return None
        eenheid = EENHEID_PER_TYPE[aansluiting.type]
        metingen = klant_repository.get_metingen_voor_aansluiting(session, aansluiting_id)
        return [
            MetingOverzicht(
                tijdstip=meting.tijdstip, waarde=meting.waarde, eenheid=eenheid,
                richting=meting.richting.value,
            )
            for meting in metingen
        ]


def get_contactmoment_berichten(
    klant_id: int, contactmoment_id: int
) -> list[ContactmomentBerichtOverzicht] | None:
    with SessionLocal() as session:
        contactmoment = klant_repository.get_contactmoment_voor_klant(session, klant_id, contactmoment_id)
        if contactmoment is None:
            return None
        berichten = klant_repository.get_berichten_voor_contactmoment(session, contactmoment_id)
        return [
            ContactmomentBerichtOverzicht(
                afzender=bericht.afzender.value,
                tekst=bericht.tekst,
                tijdstip=bericht.tijdstip,
            )
            for bericht in berichten
        ]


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
