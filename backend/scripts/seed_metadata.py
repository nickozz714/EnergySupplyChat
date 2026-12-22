"""Metadata-seed voor de chat-agent (ENER-4).

Vult TableMetadata/ColumnMetadata (schema-beschrijving voor de twee-staps
opzoeking van de agent), ExampleQuestion (few-shot vraag+SQL) en AgentInstruction
(actieve systeeminstructie) voor de domeintabellen: customer (met geografische
locatie), account, contract, connection, reading, tariff, invoice,
interaction en interaction_message. De metadata-tabellen zelf
(table_metadata, column_metadata, example_question, agent_instruction) horen niet
tot de queryable domeindata voor de agent en krijgen daarom geen eigen
TableMetadata-rij.

Gebruik:
    python backend/scripts/seed_metadata.py

Veilig om herhaald te draaien: bestaande rijen in TableMetadata, ColumnMetadata,
ExampleQuestion en AgentInstruction worden eerst gewist en daarna opnieuw
weggeschreven (geen duplicaten, en herdraaien na een tekstverbetering werkt).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.db import SessionLocal  # noqa: E402
from app.core.models import (  # noqa: E402
    AgentInstruction,
    ColumnMetadata,
    TableMetadata,
    ExampleQuestion,
)

# Per tabel: (table_name, purpose, [ (column_name, purpose, relations) ])
# relations: "PK" voor de primaire sleutel, "FK -> tabel.kolom" voor een foreign
# key, leeg voor een gewone kolom.
TABLES = [
    (
        "customer",
        "Zakelijke klant (bedrijf) van de energieleverancier. Wortel van de "
        "hiërarchie customer -> account -> contract -> connection -> reading. "
        "Bevat ook de geografische locatie van het hoofdkantoor voor plotting "
        "op kaart en vragen per plaats/provincie.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("name", "Bedrijfsnaam van de klant (varchar(255), verplicht).", ""),
            ("chamber_of_commerce_number", "KvK-nummer van het bedrijf (varchar, verplicht, uniek).", ""),
            ("address", "Postadres van het hoofdkantoor (varchar(255), optioneel).", ""),
            ("city", "Vestigingsplaats van het hoofdkantoor (varchar(100), optioneel).", ""),
            ("province", "Provincie van de vestigingsplaats (varchar(100), optioneel).", ""),
            ("latitude", "Breedtegraad van de locatie, voor kaartweergave (decimal(9,6), optioneel).", ""),
            ("longitude", "Lengtegraad van de locatie, voor kaartweergave (decimal(9,6), optioneel).", ""),
            ("created_at", "Tijdstip waarop de klant is aangemaakt (datetime, automatisch gezet).", ""),
            ("sector", "Bedrijfssector (bepaalt het verbruiksprofiel): 'industry', 'office', 'retail', 'logistics', 'hospitality' of 'agriculture' (enum, verplicht).", ""),
        ],
    ),
    (
        "account",
        "Vestiging of kostenplaats van een klant. Eén customer kan meerdere accounts "
        "hebben; elk account heeft eigen contracten.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("customer_id", "Klant waartoe dit account behoort (int, verplicht).", "FK -> customer.id"),
            ("name", "Naam van de vestiging/het account, bv. 'Vestiging Noord' (varchar, verplicht).", ""),
            ("cost_center", "Interne kostenplaatscode (varchar(100), optioneel).", ""),
            ("address", "Vestigingsadres (varchar(255), optioneel).", ""),
        ],
    ),
    (
        "contract",
        "Energiecontract onder een account, met status, looptijd en type. Eén account "
        "kan meerdere contracten hebben (ook na elkaar in de tijd).",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("account_id", "Account waaronder dit contract valt (int, verplicht).", "FK -> account.id"),
            ("contract_number", "Uniek contractnummer (varchar(50), verplicht).", ""),
            ("type", "Type energiecontract: 'fixed' (vaste prijs) of 'dynamic' (dynamische/uurprijs) (enum, verplicht).", ""),
            ("start_date", "Ingangsdatum van het contract (date, verplicht).", ""),
            ("end_date", "Einddatum van het contract (date, leeg zolang het contract loopt).", ""),
            ("status", "Status van het contract: 'active', 'ended' of 'cancelled' (enum, verplicht).", ""),
        ],
    ),
    (
        "connection",
        "Fysieke aansluiting (electricity of gas) onder een contract, met "
        "EAN-code en capaciteit. Hieraan hangen de readings. De vlaggen "
        "has_solar_panels/has_home_battery gelden alleen bij type 'electricity' "
        "en bepalen of er feed_in (reading.direction = 'feed_in') kan zijn.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("contract_id", "Contract waaronder deze aansluiting valt (int, verplicht).", "FK -> contract.id"),
            ("ean_code", "Unieke EAN-code van de aansluiting (varchar, verplicht).", ""),
            ("type", "Type aansluiting: 'electricity' of 'gas' (enum, verplicht).", ""),
            ("capacity", "Aansluitcapaciteit: kW bij electricity, m3/uur bij gas, eenheid volgt uit `type` (decimal(10,2), optioneel).", ""),
            ("address", "Adres van de aansluiting (varchar(255), optioneel).", ""),
            ("has_solar_panels", "Of er zonnepanelen op deze aansluiting zijn aangesloten (boolean, verplicht, alleen relevant bij electricity).", ""),
            ("has_home_battery", "Of er een batterij-installatie op deze aansluiting is aangesloten (boolean, verplicht, alleen relevant bij electricity).", ""),
        ],
    ),
    (
        "reading",
        "Verbruiks- of terugleveringsmeting van een connection, met timestamp, waarde, "
        "eenheid, direction en expliciete granularity. Granulariteiten "
        "(quarter_hour/hour/month/year) staan door elkaar in de tabel en moeten bij "
        "aggregaties altijd apart worden gefilterd op `granularity` om "
        "dubbeltellingen te voorkomen. Filter ook op `direction` ('consumption' versus "
        "'feed_in') voordat je waarden optelt: dit zijn tegengestelde "
        "stromen die niet zomaar bij elkaar opgeteld mogen worden.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("connection_id", "Aansluiting waarvan dit een meting is (int, verplicht).", "FK -> connection.id"),
            ("timestamp", "Tijdstip van de meting (datetime, verplicht).", ""),
            ("value", "Gemeten waarde in de eenheid van kolom `unit`, voor de granulariteit in kolom `granularity` (float, verplicht).", ""),
            ("unit", "Eenheid van de waarde, bv. 'kWh' (varchar(10), verplicht, standaard 'kWh').", ""),
            ("granularity", "Interval-type van de meting: 'quarter_hour', 'hour', 'month' of 'year' (enum, verplicht).", ""),
            ("direction", "'consumption' (afname van het net) of 'feed_in' (opwek die teruggeleverd wordt, bv. door zonnepanelen) (enum, verplicht).", ""),
            ("tariff_id", "Het tarief dat op het meettijdstip gold (voor prijsberekening); alleen gevuld bij quarter_hour-granulariteit (int, optioneel).", "FK -> tariff.id"),
        ],
    ),
    (
        "tariff",
        "Prijs per eenheid voor een aansluitingstype en direction, geldig vanaf een "
        "tijdstip. 'supply' is de kale leveringsprijs (consumption); 'feed_in' "
        "is de vergoeding voor teruggeleverde stroom (alleen bij electricity, "
        "beduidend lager dan de leveringsprijs). Staat los van reading zodat "
        "kosten/vergoeding = waarde x geldend tarief kan worden afgeleid via "
        "`reading.tariff_id`.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("type", "Aansluitingstype waarvoor dit tarief geldt: 'electricity' of 'gas' (enum, verplicht).", ""),
            ("direction", "'supply' (verbruikstarief) of 'feed_in' (terugleververgoeding, alleen electricity) (enum, verplicht).", ""),
            ("valid_from", "Tijdstip vanaf wanneer dit tarief geldt (datetime, verplicht).", ""),
            ("price_per_unit", "Prijs per eenheid: euro per kWh bij electricity, euro per m3 bij gas (float, verplicht).", ""),
        ],
    ),
    (
        "invoice",
        "Factuur aan een customer, optioneel gekoppeld aan een specifiek contract. "
        "Dekt een periode (period_from t/m period_to) en is berekend uit de "
        "echte readings van die periode: amount = leveringskosten - "
        "terugleververgoeding. Facturen zonder lopend contract "
        "(bv. een eindafrekening) moeten kunnen; daarom is contract_id optioneel "
        "terwijl customer_id altijd verplicht is.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("customer_id", "Klant aan wie de factuur is gericht (int, verplicht).", "FK -> customer.id"),
            ("contract_id", "Contract waarop de factuur betrekking heeft (int, optioneel: leeg bij facturen zonder lopend contract).", "FK -> contract.id"),
            ("invoice_number", "Uniek factuurnummer (varchar(50), verplicht).", ""),
            ("amount", "Totaal factuurbedrag: leveringskosten - terugleververgoeding (float, verplicht).", ""),
            ("period_from", "Eerste dag van de periode waarop deze factuur betrekking heeft (date, verplicht).", ""),
            ("period_to", "Laatste dag van de periode waarop deze factuur betrekking heeft (date, verplicht).", ""),
            ("date", "Factuurdatum (date, verplicht).", ""),
            ("status", "Status van de factuur: 'open', 'paid' of 'overdue' (enum, verplicht).", ""),
        ],
    ),
    (
        "interaction",
        "Klantcontactmoment (bv. een chatsessie), met een AI-samenvatting. Bevat "
        "de losse berichten via de tabel interaction_message.",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("customer_id", "Klant waarover dit contactmoment gaat (int, verplicht).", "FK -> customer.id"),
            ("session_id", "Chatsessie-identifier; vervolgvragen met dezelfde session_id horen bij hetzelfde contactmoment (varchar, verplicht).", ""),
            ("summary", "AI-gegenereerde samenvatting van het contactmoment (text, optioneel).", ""),
            ("created_at", "Tijdstip waarop het contactmoment is aangemaakt (datetime, automatisch gezet).", ""),
        ],
    ),
    (
        "interaction_message",
        "Eén bericht binnen een interaction. Samen vormen de berichten van een "
        "interaction de volledige chatgeschiedenis (user + agent).",
        [
            ("id", "Primaire sleutel (int, auto increment).", "PK"),
            ("interaction_id", "Contactmoment waartoe dit bericht behoort (int, verplicht).", "FK -> interaction.id"),
            ("sender", "Wie het bericht verstuurde: 'user' of 'agent' (enum, verplicht).", ""),
            ("text", "Inhoud van het bericht (text, verplicht).", ""),
            ("timestamp", "Tijdstip van het bericht (datetime, automatisch gezet).", ""),
        ],
    ),
]

EXAMPLE_QUESTIONS = [
    (
        "Hoeveel klanten hebben we in totaal?",
        "SELECT COUNT(*) AS customer_count FROM customer",
    ),
    (
        "Welke klanten hebben een actief contract?",
        "SELECT DISTINCT cu.name FROM customer cu "
        "JOIN account a ON a.customer_id = cu.id "
        "JOIN contract co ON co.account_id = a.id "
        "WHERE co.status = 'active' LIMIT 50",
    ),
    (
        "Wat is het totale verbruik (kWh) per aansluiting over de laatste 30 dagen, op kwartierniveau?",
        "SELECT connection_id, SUM(value) AS total_kwh FROM reading "
        "WHERE granularity = 'quarter_hour' AND unit = 'kWh' AND direction = 'consumption' "
        "AND timestamp >= NOW() - INTERVAL 30 DAY "
        "GROUP BY connection_id LIMIT 100",
    ),
    (
        "Welke facturen staan nog open?",
        "SELECT invoice_number, amount, date FROM invoice WHERE status = 'open' LIMIT 50",
    ),
    (
        "Hoeveel contactmomenten zijn er per klant geregistreerd?",
        "SELECT customer_id, COUNT(*) AS interaction_count FROM interaction "
        "GROUP BY customer_id LIMIT 100",
    ),
    (
        "Welke aansluitingen zijn van het type gas, en wat is hun capaciteit?",
        "SELECT id, ean_code, capacity FROM connection WHERE type = 'gas' LIMIT 100",
    ),
    (
        "Wat is het meest recente geldende elektriciteitstarief per kWh?",
        "SELECT price_per_unit, valid_from FROM tariff "
        "WHERE type = 'electricity' AND direction = 'supply' ORDER BY valid_from DESC LIMIT 1",
    ),
    (
        "Welke contracten lopen nog (geen einddatum en status actief)?",
        "SELECT co.contract_number, co.status FROM contract co "
        "WHERE co.end_date IS NULL AND co.status = 'active' LIMIT 50",
    ),
    (
        "Welke aansluitingen hebben zonnepanelen?",
        "SELECT id, ean_code, has_home_battery FROM connection WHERE has_solar_panels = TRUE LIMIT 100",
    ),
    (
        "Wat is de totale terugleververgoeding per aansluiting over de laatste 30 dagen?",
        "SELECT r.connection_id, SUM(r.value * t.price_per_unit) AS compensation_euro "
        "FROM reading r JOIN tariff t ON t.id = r.tariff_id "
        "WHERE r.direction = 'feed_in' AND r.granularity = 'quarter_hour' "
        "AND r.timestamp >= NOW() - INTERVAL 30 DAY "
        "GROUP BY r.connection_id LIMIT 100",
    ),
    (
        "Hoeveel klanten zitten er per provincie?",
        "SELECT province, COUNT(*) AS customer_count FROM customer "
        "GROUP BY province ORDER BY customer_count DESC LIMIT 50",
    ),
    (
        "Welke klanten zitten in Zuid-Holland?",
        "SELECT name, city FROM customer WHERE province = 'Zuid-Holland' LIMIT 100",
    ),
    (
        "Wat is de omzet per klant per maand?",
        "SELECT customer_id, period_from, SUM(amount) AS revenue FROM invoice "
        "GROUP BY customer_id, period_from ORDER BY customer_id, period_from LIMIT 100",
    ),
    (
        "Wat was de inhoud van het laatste afgeronde contactmoment van een klant?",
        "SELECT customer_id, id, created_at, summary FROM interaction "
        "WHERE summary IS NOT NULL ORDER BY created_at DESC LIMIT 100",
    ),
]

AGENT_INSTRUCTION = """\
Je bent de chatassistent van EnergySupplyChat, een energieleverancier voor \
zakelijke klanten. Je helpt medewerkers van het klantenserviceteam met vragen \
over klanten (inclusief hun vestigingsplaats/provincie), accounts, contracten, \
aansluitingen, metingen (consumption en feed_in), tarieven, \
facturen en contactmomenten.

Toon: zakelijk en behulpzaam. Antwoord duidelijk en to-the-point, zonder \
overbodige beleefdheidsformules.

Werkwijze: zoek eerst in TableMetadata welke tabellen relevant zijn voor de \
vraag, haal daarna de ColumnMetadata van die tabellen op om een correcte SQL- \
query te schrijven. Gebruik ExampleQuestion als voorbeeld bij vergelijkbare \
vragen. Let bij reading altijd op de kolommen `granularity` en `direction`: \
filter daarop voordat je waarden optelt, anders tel je quarter_hour- en \
maandcijfers of consumption en feed_in dubbel/tegen elkaar op.

Contactmomenten: een interaction wordt al aangemaakt zodra de eerste vraag \
van een sessie binnenkomt, nog vóórdat het antwoord bekend is; het veld \
`summary` wordt pas na afloop van die vraag gevuld. Vraagt iemand naar het \
laatste/meest recente contactmoment van een klant, filter dan op \
`summary IS NOT NULL`, anders kan de nog lege interaction van de \
huidige vraag zelf als resultaat verschijnen.

Omzet en gefactureerde bedragen: gebruik hiervoor altijd de tabel `invoice` \
(kolom `amount`, periode via `period_from`/`period_to`), niet een berekening \
via `reading x tariff`. Die laatste is alleen een losse verbruiksberekening en \
dekt geen volledige of gefactureerde periodes.

Grens: beantwoord uitsluitend vragen op basis van gegevens die daadwerkelijk \
in deze database staan. Verzin geen cijfers, aannames of schattingen. Is een \
vraag niet te beantwoorden met de beschikbare tabellen, zeg dat dan expliciet \
in plaats van te gokken."""


def main():
    session = SessionLocal()
    try:
        # Idempotent: eerst wissen (kind vóór ouder i.v.m. FK), dan opnieuw vullen.
        session.query(ColumnMetadata).delete()
        session.query(TableMetadata).delete()
        session.query(ExampleQuestion).delete()
        session.query(AgentInstruction).delete()
        session.flush()

        print(f"Vul TableMetadata/ColumnMetadata voor {len(TABLES)} tabellen...")
        for table_name, purpose, columns in TABLES:
            table = TableMetadata(table_name=table_name, purpose=purpose)
            session.add(table)
            session.flush()
            for column_name, column_purpose, relations in columns:
                session.add(ColumnMetadata(
                    table_metadata_id=table.id,
                    column_name=column_name,
                    purpose=column_purpose,
                    relations=relations or None,
                ))

        print(f"Vul {len(EXAMPLE_QUESTIONS)} ExampleQuestion-rijen...")
        for question, sql in EXAMPLE_QUESTIONS:
            session.add(ExampleQuestion(question=question, example_sql=sql))

        print("Vul de actieve AgentInstruction...")
        session.add(AgentInstruction(instruction=AGENT_INSTRUCTION, active=True))

        session.commit()
        print("Klaar: metadata succesvol weggeschreven.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
