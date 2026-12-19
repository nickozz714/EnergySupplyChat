"""Metadata-seed voor de chat-agent (ENER-4).

Vult TabelMetadata/KolomMetadata (schema-beschrijving voor de twee-staps
opzoeking van de agent), VoorbeeldVraag (few-shot vraag+SQL) en AgentInstructie
(actieve systeeminstructie) voor de domeintabellen: klant (met geografische
locatie), account, contract, aansluiting, meting, tarief, factuur,
contactmoment en contactmoment_bericht. De metadata-tabellen zelf
(tabel_metadata, kolom_metadata, voorbeeld_vraag, agent_instructie) horen niet
tot de queryable domeindata voor de agent en krijgen daarom geen eigen
TabelMetadata-rij.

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
        "hiërarchie klant -> account -> contract -> aansluiting -> meting. "
        "Bevat ook de geografische locatie van het hoofdkantoor voor plotting "
        "op kaart en vragen per plaats/provincie.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("naam", "Bedrijfsnaam van de klant (varchar(255), verplicht).", ""),
            ("kvk_nummer", "KvK-nummer van het bedrijf (varchar, verplicht, uniek).", ""),
            ("adres", "Postadres van het hoofdkantoor (varchar(255), optioneel).", ""),
            ("plaats", "Vestigingsplaats van het hoofdkantoor (varchar(100), optioneel).", ""),
            ("provincie", "Provincie van de vestigingsplaats (varchar(100), optioneel).", ""),
            ("latitude", "Breedtegraad van de locatie, voor kaartweergave (decimal(9,6), optioneel).", ""),
            ("longitude", "Lengtegraad van de locatie, voor kaartweergave (decimal(9,6), optioneel).", ""),
            ("aangemaakt_op", "Tijdstip waarop de klant is aangemaakt (datetime, automatisch gezet).", ""),
            ("sector", "Bedrijfssector (bepaalt het verbruiksprofiel): 'industrie', 'kantoor', 'retail', 'logistiek', 'horeca' of 'agrarisch' (enum, verplicht).", ""),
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
        "Energiecontract onder een account, met status, looptijd en type. Eén account "
        "kan meerdere contracten hebben (ook na elkaar in de tijd).",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("account_id", "Account waaronder dit contract valt (int, verplicht).", "FK -> account.id"),
            ("contractnummer", "Uniek contractnummer (varchar(50), verplicht).", ""),
            ("type", "Type energiecontract: 'vast' (vaste prijs) of 'dynamisch' (dynamische/uurprijs) (enum, verplicht).", ""),
            ("startdatum", "Ingangsdatum van het contract (date, verplicht).", ""),
            ("einddatum", "Einddatum van het contract (date, leeg zolang het contract loopt).", ""),
            ("status", "Status van het contract: 'actief', 'beeindigd' of 'opgezegd' (enum, verplicht).", ""),
        ],
    ),
    (
        "aansluiting",
        "Fysieke aansluiting (elektriciteit of gas) onder een contract, met "
        "EAN-code en capaciteit. Hieraan hangen de metingen. De vlaggen "
        "heeft_zonnepanelen/heeft_thuisbatterij gelden alleen bij type 'elektriciteit' "
        "en bepalen of er teruglevering (meting.richting = 'teruglevering') kan zijn.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("contract_id", "Contract waaronder deze aansluiting valt (int, verplicht).", "FK -> contract.id"),
            ("ean_code", "Unieke EAN-code van de aansluiting (varchar, verplicht).", ""),
            ("type", "Type aansluiting: 'elektriciteit' of 'gas' (enum, verplicht).", ""),
            ("capaciteit", "Aansluitcapaciteit: kW bij elektriciteit, m3/uur bij gas, eenheid volgt uit `type` (decimal(10,2), optioneel).", ""),
            ("adres", "Adres van de aansluiting (varchar(255), optioneel).", ""),
            ("heeft_zonnepanelen", "Of er zonnepanelen op deze aansluiting zijn aangesloten (boolean, verplicht, alleen relevant bij elektriciteit).", ""),
            ("heeft_thuisbatterij", "Of er een batterij-installatie op deze aansluiting is aangesloten (boolean, verplicht, alleen relevant bij elektriciteit).", ""),
        ],
    ),
    (
        "meting",
        "Verbruiks- of teruglevertingsmeting van een aansluiting, met tijdstip, waarde, "
        "eenheid, richting en expliciete granulariteit. Granulariteiten "
        "(kwartier/uur/maand/jaar) staan door elkaar in de tabel en moeten bij "
        "aggregaties altijd apart worden gefilterd op `granulariteit` om "
        "dubbeltellingen te voorkomen. Filter ook op `richting` ('verbruik' versus "
        "'teruglevering') voordat je waarden optelt: dit zijn tegengestelde "
        "stromen die niet zomaar bij elkaar opgeteld mogen worden.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("aansluiting_id", "Aansluiting waarvan dit een meting is (int, verplicht).", "FK -> aansluiting.id"),
            ("tijdstip", "Tijdstip van de meting (datetime, verplicht).", ""),
            ("waarde", "Gemeten waarde in de eenheid van kolom `eenheid`, voor de granulariteit in kolom `granulariteit` (float, verplicht).", ""),
            ("eenheid", "Eenheid van de waarde, bv. 'kWh' (varchar(10), verplicht, standaard 'kWh').", ""),
            ("granulariteit", "Interval-type van de meting: 'kwartier', 'uur', 'maand' of 'jaar' (enum, verplicht).", ""),
            ("richting", "'verbruik' (afname van het net) of 'teruglevering' (opwek die teruggeleverd wordt, bv. door zonnepanelen) (enum, verplicht).", ""),
            ("tarief_id", "Het tarief dat op het meettijdstip gold (voor prijsberekening); alleen gevuld bij kwartier-granulariteit (int, optioneel).", "FK -> tarief.id"),
        ],
    ),
    (
        "tarief",
        "Prijs per eenheid voor een aansluitingstype en richting, geldig vanaf een "
        "tijdstip. 'levering' is de kale leveringsprijs (verbruik); 'teruglevering' "
        "is de vergoeding voor teruggeleverde stroom (alleen bij elektriciteit, "
        "beduidend lager dan de leveringsprijs). Staat los van meting zodat "
        "kosten/vergoeding = waarde x geldend tarief kan worden afgeleid via "
        "`meting.tarief_id`.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("type", "Aansluitingstype waarvoor dit tarief geldt: 'elektriciteit' of 'gas' (enum, verplicht).", ""),
            ("richting", "'levering' (verbruikstarief) of 'teruglevering' (terugleververgoeding, alleen elektriciteit) (enum, verplicht).", ""),
            ("geldig_vanaf", "Tijdstip vanaf wanneer dit tarief geldt (datetime, verplicht).", ""),
            ("prijs_per_eenheid", "Prijs per eenheid: euro per kWh bij elektriciteit, euro per m3 bij gas (float, verplicht).", ""),
        ],
    ),
    (
        "factuur",
        "Factuur aan een klant, optioneel gekoppeld aan een specifiek contract. "
        "Dekt een periode (periode_van t/m periode_tot) en is berekend uit de "
        "echte metingen van die periode: bedrag = leveringskosten - "
        "terugleververgoeding. Facturen zonder lopend contract "
        "(bv. een eindafrekening) moeten kunnen; daarom is contract_id optioneel "
        "terwijl klant_id altijd verplicht is.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("klant_id", "Klant aan wie de factuur is gericht (int, verplicht).", "FK -> klant.id"),
            ("contract_id", "Contract waarop de factuur betrekking heeft (int, optioneel: leeg bij facturen zonder lopend contract).", "FK -> contract.id"),
            ("factuurnummer", "Uniek factuurnummer (varchar(50), verplicht).", ""),
            ("bedrag", "Totaal factuurbedrag: leveringskosten - terugleververgoeding (float, verplicht).", ""),
            ("periode_van", "Eerste dag van de periode waarop deze factuur betrekking heeft (date, verplicht).", ""),
            ("periode_tot", "Laatste dag van de periode waarop deze factuur betrekking heeft (date, verplicht).", ""),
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
            ("sessie_id", "Chatsessie-identifier; vervolgvragen met dezelfde sessie_id horen bij hetzelfde contactmoment (varchar, verplicht).", ""),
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
        "WHERE granulariteit = 'kwartier' AND eenheid = 'kWh' AND richting = 'verbruik' "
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
        "WHERE type = 'elektriciteit' AND richting = 'levering' ORDER BY geldig_vanaf DESC LIMIT 1",
    ),
    (
        "Welke contracten lopen nog (geen einddatum en status actief)?",
        "SELECT c.contractnummer, c.status FROM contract c "
        "WHERE c.einddatum IS NULL AND c.status = 'actief' LIMIT 50",
    ),
    (
        "Welke aansluitingen hebben zonnepanelen?",
        "SELECT id, ean_code, heeft_thuisbatterij FROM aansluiting WHERE heeft_zonnepanelen = TRUE LIMIT 100",
    ),
    (
        "Wat is de totale terugleververgoeding per aansluiting over de laatste 30 dagen?",
        "SELECT m.aansluiting_id, SUM(m.waarde * t.prijs_per_eenheid) AS vergoeding_euro "
        "FROM meting m JOIN tarief t ON t.id = m.tarief_id "
        "WHERE m.richting = 'teruglevering' AND m.granulariteit = 'kwartier' "
        "AND m.tijdstip >= NOW() - INTERVAL 30 DAY "
        "GROUP BY m.aansluiting_id LIMIT 100",
    ),
    (
        "Hoeveel klanten zitten er per provincie?",
        "SELECT provincie, COUNT(*) AS aantal_klanten FROM klant "
        "GROUP BY provincie ORDER BY aantal_klanten DESC LIMIT 50",
    ),
    (
        "Welke klanten zitten in Zuid-Holland?",
        "SELECT naam, plaats FROM klant WHERE provincie = 'Zuid-Holland' LIMIT 100",
    ),
    (
        "Wat is de omzet per klant per maand?",
        "SELECT klant_id, periode_van, SUM(bedrag) AS omzet FROM factuur "
        "GROUP BY klant_id, periode_van ORDER BY klant_id, periode_van LIMIT 100",
    ),
    (
        "Wat was de inhoud van het laatste afgeronde contactmoment van een klant?",
        "SELECT klant_id, id, aangemaakt_op, samenvatting FROM contactmoment "
        "WHERE samenvatting IS NOT NULL ORDER BY aangemaakt_op DESC LIMIT 100",
    ),
]

AGENT_INSTRUCTIE = """\
Je bent de chatassistent van EnergySupplyChat, een energieleverancier voor \
zakelijke klanten. Je helpt medewerkers van het klantenserviceteam met vragen \
over klanten (inclusief hun vestigingsplaats/provincie), accounts, contracten, \
aansluitingen, metingen (verbruik en teruglevering), tarieven, \
facturen en contactmomenten.

Toon: zakelijk en behulpzaam. Antwoord duidelijk en to-the-point, zonder \
overbodige beleefdheidsformules.

Werkwijze: zoek eerst in TabelMetadata welke tabellen relevant zijn voor de \
vraag, haal daarna de KolomMetadata van die tabellen op om een correcte SQL- \
query te schrijven. Gebruik VoorbeeldVraag als voorbeeld bij vergelijkbare \
vragen. Let bij meting altijd op de kolommen `granulariteit` en `richting`: \
filter daarop voordat je waarden optelt, anders tel je kwartier- en \
maandcijfers of verbruik en teruglevering dubbel/tegen elkaar op.

Contactmomenten: een contactmoment wordt al aangemaakt zodra de eerste vraag \
van een sessie binnenkomt, nog vóórdat het antwoord bekend is; het veld \
`samenvatting` wordt pas na afloop van die vraag gevuld. Vraagt iemand naar het \
laatste/meest recente contactmoment van een klant, filter dan op \
`samenvatting IS NOT NULL`, anders kan het nog lege contactmoment van de \
huidige vraag zelf als resultaat verschijnen.

Omzet en gefactureerde bedragen: gebruik hiervoor altijd de tabel `factuur` \
(kolom `bedrag`, periode via `periode_van`/`periode_tot`), niet een berekening \
via `meting x tarief`. Die laatste is alleen een losse verbruiksberekening en \
dekt geen volledige of gefactureerde periodes.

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
