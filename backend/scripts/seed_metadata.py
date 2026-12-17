"""Metadata-seed voor de chat-agent (ENER-4).

Vult TabelMetadata/KolomMetadata (schema-beschrijving voor de twee-staps
opzoeking van de agent), VoorbeeldVraag (few-shot vraag+SQL) en AgentInstructie
(actieve systeeminstructie) voor de domeintabellen uit ENER-2/ENER-3: klant,
account, contract, aansluiting, meting, tarief, factuur, contactmoment en
contactmoment_bericht. De metadata-tabellen zelf (tabel_metadata, kolom_metadata,
voorbeeld_vraag, agent_instructie) horen niet tot de queryable domeindata voor
de agent en krijgen daarom geen eigen TabelMetadata-rij.

Gebruik:
    python backend/scripts/seed_metadata.py

Veilig om herhaald te draaien: bestaande rijen in TabelMetadata, KolomMetadata,
VoorbeeldVraag en AgentInstructie worden eerst gewist en daarna opnieuw
weggeschreven (geen duplicaten, en herdraaien na een tekstverbetering werkt).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.db import SessionLocal  # noqa: E402
from app.core.models import (  # noqa: E402
    AgentInstructie,
    KolomMetadata,
    TabelMetadata,
    VoorbeeldVraag,
)

# Per tabel: (tabelnaam, doel, [ (kolomnaam, doel, relaties) ])
# relaties: "PK" voor de primaire sleutel, "FK -> tabel.kolom" voor een foreign
# key, leeg voor een gewone kolom.
TABELLEN = [
    (
        "klant",
        "Zakelijke klant (bedrijf) van de energieleverancier. Wortel van de "
        "hiërarchie klant -> account -> contract -> aansluiting -> meting.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("naam", "Bedrijfsnaam van de klant (varchar(255), verplicht).", ""),
            ("kvk_nummer", "KvK-nummer van het bedrijf (varchar, optioneel, uniek indien ingevuld).", ""),
            ("adres", "Postadres van het hoofdkantoor (varchar(255), optioneel).", ""),
            ("aangemaakt_op", "Tijdstip waarop de klant is aangemaakt (datetime, automatisch gezet).", ""),
        ],
    ),
    (
        "account",
        "Vestiging of kostenplaats van een klant. Eén klant kan meerdere accounts "
        "hebben; elk account heeft eigen contracten.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("klant_id", "Klant waartoe dit account behoort (int, verplicht).", "FK -> klant.id"),
            ("naam", "Naam van de vestiging/het account, bv. 'Vestiging Noord' (varchar, verplicht).", ""),
            ("kostenplaats", "Interne kostenplaatscode (varchar(100), optioneel).", ""),
            ("adres", "Vestigingsadres (varchar(255), optioneel).", ""),
        ],
    ),
    (
        "contract",
        "Energiecontract onder een account, met status en looptijd. Eén account "
        "kan meerdere contracten hebben (ook na elkaar in de tijd).",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("account_id", "Account waaronder dit contract valt (int, verplicht).", "FK -> account.id"),
            ("contractnummer", "Uniek contractnummer (varchar(50), verplicht).", ""),
            ("startdatum", "Ingangsdatum van het contract (date, verplicht).", ""),
            ("einddatum", "Einddatum van het contract (date, leeg zolang het contract loopt).", ""),
            ("status", "Status van het contract: 'actief', 'beeindigd' of 'opgezegd' (enum, verplicht).", ""),
        ],
    ),
    (
        "aansluiting",
        "Fysieke aansluiting (elektriciteit of gas) onder een contract, met "
        "EAN-code en capaciteit. Hieraan hangen de metingen.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("contract_id", "Contract waaronder deze aansluiting valt (int, verplicht).", "FK -> contract.id"),
            ("ean_code", "Unieke EAN-code van de aansluiting (varchar, verplicht).", ""),
            ("type", "Type aansluiting: 'elektriciteit' of 'gas' (enum, verplicht).", ""),
            ("capaciteit", "Aansluitcapaciteit: kW bij elektriciteit, m3/uur bij gas, eenheid volgt uit `type` (decimal(10,2), optioneel).", ""),
            ("adres", "Adres van de aansluiting (varchar(255), optioneel).", ""),
        ],
    ),
    (
        "meting",
        "Verbruiksmeting van een aansluiting, met tijdstip, waarde, eenheid en "
        "expliciete granulariteit. Granulariteiten (kwartier/uur/maand/jaar) "
        "staan door elkaar in de tabel en moeten bij aggregaties altijd apart "
        "worden gefilterd op `granulariteit` om dubbeltellingen te voorkomen.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("aansluiting_id", "Aansluiting waarvan dit een meting is (int, verplicht).", "FK -> aansluiting.id"),
            ("tijdstip", "Tijdstip van de meting (datetime, verplicht).", ""),
            ("waarde", "Gemeten verbruikswaarde in de eenheid van kolom `eenheid`, voor de granulariteit in kolom `granulariteit` (float, verplicht).", ""),
            ("eenheid", "Eenheid van de waarde, bv. 'kWh' (varchar(10), verplicht, standaard 'kWh').", ""),
            ("granulariteit", "Interval-type van de meting: 'kwartier', 'uur', 'maand' of 'jaar' (enum, verplicht).", ""),
        ],
    ),
    (
        "tarief",
        "Prijs per eenheid voor een aansluitingstype, geldig vanaf een tijdstip. "
        "Staat los van meting zodat kosten = verbruik x geldend tarief kan "
        "worden afgeleid; gebruik de meest recente rij vóór het meettijdstip.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("type", "Aansluitingstype waarvoor dit tarief geldt: 'elektriciteit' of 'gas' (enum, verplicht).", ""),
            ("geldig_vanaf", "Tijdstip vanaf wanneer dit tarief geldt (datetime, verplicht).", ""),
            ("prijs_per_eenheid", "Prijs per eenheid: euro per kWh bij elektriciteit, euro per m3 bij gas (float, verplicht).", ""),
        ],
    ),
    (
        "factuur",
        "Factuur aan een klant, optioneel gekoppeld aan een specifiek contract. "
        "Facturen zonder lopend contract (bv. een eindafrekening) moeten kunnen; "
        "daarom is contract_id optioneel terwijl klant_id altijd verplicht is.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("klant_id", "Klant aan wie de factuur is gericht (int, verplicht).", "FK -> klant.id"),
            ("contract_id", "Contract waarop de factuur betrekking heeft (int, optioneel: leeg bij facturen zonder lopend contract).", "FK -> contract.id"),
            ("factuurnummer", "Uniek factuurnummer (varchar(50), verplicht).", ""),
            ("bedrag", "Factuurbedrag (float, verplicht).", ""),
            ("datum", "Factuurdatum (date, verplicht).", ""),
            ("status", "Status van de factuur: 'open', 'betaald' of 'te_laat' (enum, verplicht).", ""),
        ],
    ),
    (
        "contactmoment",
        "Klantcontactmoment (bv. een chatsessie), met een AI-samenvatting. Bevat "
        "de losse berichten via de tabel contactmoment_bericht.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("klant_id", "Klant waarover dit contactmoment gaat (int, verplicht).", "FK -> klant.id"),
            ("samenvatting", "AI-gegenereerde samenvatting van het contactmoment (text, optioneel).", ""),
            ("aangemaakt_op", "Tijdstip waarop het contactmoment is aangemaakt (datetime, automatisch gezet).", ""),
        ],
    ),
    (
        "contactmoment_bericht",
        "Eén bericht binnen een contactmoment. Samen vormen de berichten van een "
        "contactmoment de volledige chatgeschiedenis (gebruiker + agent).",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("contactmoment_id", "Contactmoment waartoe dit bericht behoort (int, verplicht).", "FK -> contactmoment.id"),
            ("afzender", "Wie het bericht verstuurde: 'gebruiker' of 'agent' (enum, verplicht).", ""),
            ("tekst", "Inhoud van het bericht (text, verplicht).", ""),
            ("tijdstip", "Tijdstip van het bericht (datetime, automatisch gezet).", ""),
        ],
    ),
]

VOORBEELDVRAGEN = [
    (
        "Hoeveel klanten hebben we in totaal?",
        "SELECT COUNT(*) AS aantal_klanten FROM klant",
    ),
    (
        "Welke klanten hebben een actief contract?",
        "SELECT DISTINCT k.naam FROM klant k "
        "JOIN account a ON a.klant_id = k.id "
        "JOIN contract c ON c.account_id = a.id "
        "WHERE c.status = 'actief' LIMIT 50",
    ),
    (
        "Wat is het totale verbruik (kWh) per aansluiting over de laatste 30 dagen, op kwartierniveau?",
        "SELECT aansluiting_id, SUM(waarde) AS totaal_kwh FROM meting "
        "WHERE granulariteit = 'kwartier' AND eenheid = 'kWh' "
        "AND tijdstip >= NOW() - INTERVAL 30 DAY "
        "GROUP BY aansluiting_id LIMIT 100",
    ),
    (
        "Welke facturen staan nog open?",
        "SELECT factuurnummer, bedrag, datum FROM factuur WHERE status = 'open' LIMIT 50",
    ),
    (
        "Hoeveel contactmomenten zijn er per klant geregistreerd?",
        "SELECT klant_id, COUNT(*) AS aantal_contactmomenten FROM contactmoment "
        "GROUP BY klant_id LIMIT 100",
    ),
    (
        "Welke aansluitingen zijn van het type gas, en wat is hun capaciteit?",
        "SELECT id, ean_code, capaciteit FROM aansluiting WHERE type = 'gas' LIMIT 100",
    ),
    (
        "Wat is het meest recente geldende elektriciteitstarief per kWh?",
        "SELECT prijs_per_eenheid, geldig_vanaf FROM tarief "
        "WHERE type = 'elektriciteit' ORDER BY geldig_vanaf DESC LIMIT 1",
    ),
    (
        "Welke contracten lopen nog (geen einddatum en status actief)?",
        "SELECT c.contractnummer, c.status FROM contract c "
        "WHERE c.einddatum IS NULL AND c.status = 'actief' LIMIT 50",
    ),
]

AGENT_INSTRUCTIE = """\
Je bent de chatassistent van EnergySupplyChat, een energieleverancier voor \
zakelijke klanten. Je helpt medewerkers van het klantenserviceteam met vragen \
over klanten, accounts, contracten, aansluitingen, metingen, tarieven, \
facturen en contactmomenten.

Toon: zakelijk en behulpzaam. Antwoord duidelijk en to-the-point, zonder \
overbodige beleefdheidsformules.

Werkwijze: zoek eerst in TabelMetadata welke tabellen relevant zijn voor de \
vraag, haal daarna de KolomMetadata van die tabellen op om een correcte SQL- \
query te schrijven. Gebruik VoorbeeldVraag als voorbeeld bij vergelijkbare \
vragen.

Grens: beantwoord uitsluitend vragen op basis van gegevens die daadwerkelijk \
in deze database staan. Verzin geen cijfers, aannames of schattingen. Is een \
vraag niet te beantwoorden met de beschikbare tabellen, zeg dat dan expliciet \
in plaats van te gokken."""


def main():
    session = SessionLocal()
    try:
        # Idempotent: eerst wissen (kind vóór ouder i.v.m. FK), dan opnieuw vullen.
        session.query(KolomMetadata).delete()
        session.query(TabelMetadata).delete()
        session.query(VoorbeeldVraag).delete()
        session.query(AgentInstructie).delete()
        session.flush()

        print(f"Vul TabelMetadata/KolomMetadata voor {len(TABELLEN)} tabellen...")
        for tabelnaam, doel, kolommen in TABELLEN:
            tabel = TabelMetadata(tabelnaam=tabelnaam, doel=doel)
            session.add(tabel)
            session.flush()
            for kolomnaam, kolom_doel, relaties in kolommen:
                session.add(KolomMetadata(
                    tabel_metadata_id=tabel.id,
                    kolomnaam=kolomnaam,
                    doel=kolom_doel,
                    relaties=relaties or None,
                ))

        print(f"Vul {len(VOORBEELDVRAGEN)} VoorbeeldVraag-rijen...")
        for vraag, sql in VOORBEELDVRAGEN:
            session.add(VoorbeeldVraag(vraag=vraag, voorbeeld_sql=sql))

        print("Vul de actieve AgentInstructie...")
        session.add(AgentInstructie(instructie=AGENT_INSTRUCTIE, actief=True))

        session.commit()
        print("Klaar: metadata succesvol weggeschreven.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
