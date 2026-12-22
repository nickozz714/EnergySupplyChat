"""Mock-datagenerator voor EnergySupplyChat (ENER-3).

Vult een lege database met realistische zakelijke energieklanten: klanten
(met geografische locatie), accounts, contracten, aansluitingen (met
optioneel zonnepanelen/thuisbatterij), kwartier- en maandmetingen (verbruik
én teruglevering), kwartier-tarieven (levering + teruglevering) en contactmomenten.

Gebruik:
    python backend/scripts/seed_data.py

Veilig om herhaald te draaien: staat er al klantdata in de database, dan
doet het script niets (geen duplicaten).
"""
import calendar
import itertools
import math
import random
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, text  # noqa: E402
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.core.models import (  # noqa: E402
    Connection,
    ConnectionType,
    Account,
    Sender,
    Interaction,
    InteractionMessage,
    Contract,
    ContractStatus,
    ContractType,
    Invoice,
    InvoiceStatus,
    ReadingGranularity,
    Customer,
    CustomerSector,
    Reading,
    ReadingDirection,
    Tariff,
    TariffDirection,
)

NOW = datetime.now(timezone.utc)
TODAY = NOW.date()
QUARTER_HOUR_DAYS = 30  # minstens de laatste 30 dagen, zie opdracht
MONTH_PERIOD = 12  # laatste jaar, laatste 12 volledige maanden

LEGAL_FORMS = ["B.V.", "N.V.", "V.O.F.", "Coöperatie U.A."]
SURNAMES = [
    "Van der Berg", "De Groot", "Jansen", "Bakker", "Visser", "Smit",
    "Meijer", "De Boer", "Mulder", "De Vries", "Peters", "Hendriks",
    "Dekker", "Brouwer", "De Wit", "Dijkstra", "Smeets", "Kuipers",
    "Verhoeven", "Timmermans", "Van Dam", "Willems",
]
INDUSTRY_WORDS = [
    "Logistiek", "Techniek", "Bouw", "Groothandel", "Metaal", "Transport",
    "Verpakkingen", "Food", "Zorg", "Horeca", "Retail", "Energie",
    "Installatietechniek", "Kunststoffen", "Agro", "Facilitair",
]
STREET_NAMES = [
    "Industrieweg", "Havenkade", "Handelsstraat", "Fabrieksweg", "Marktplein",
    "Nijverheidslaan", "Energieweg", "Stationsplein", "Dorpsstraat", "Kanaalweg",
]

# Plaatsen waar klanten gevestigd kunnen zijn: (provincie, lat, lon) van het
# centrum. Klantlocaties krijgen hier nog een kleine jitter overheen zodat ze
# niet allemaal exact op hetzelfde punt vallen.
CITIES = {
    "Rotterdam": ("Zuid-Holland", 51.9225, 4.47917),
    "Utrecht": ("Utrecht", 52.0907, 5.1214),
    "Eindhoven": ("Noord-Brabant", 51.4416, 5.4697),
    "Groningen": ("Groningen", 53.2194, 6.5665),
    "Tilburg": ("Noord-Brabant", 51.5555, 5.0913),
    "Arnhem": ("Gelderland", 51.9851, 5.8987),
    "Zwolle": ("Overijssel", 52.5168, 6.0830),
    "Breda": ("Noord-Brabant", 51.5719, 4.7683),
}

# Verbruiksprofiel per bedrijfssector, gebruikt om realistische verbruikscurves
# te genereren. De sleutels komen 1-op-1 overeen met CustomerSector.
PROFILES = {
    "industry": dict(electricity_kw=(80, 400), gas_m3=(40, 150), day_amplitude=0.15, gas_season=0.3, weekend_factor=0.85),
    "office": dict(electricity_kw=(15, 60), gas_m3=(6, 25), day_amplitude=0.7, gas_season=0.6, weekend_factor=0.15),
    "retail": dict(electricity_kw=(10, 45), gas_m3=(4, 16), day_amplitude=0.6, gas_season=0.5, weekend_factor=0.9),
    "logistics": dict(electricity_kw=(25, 120), gas_m3=(6, 20), day_amplitude=0.3, gas_season=0.4, weekend_factor=0.6),
    "hospitality": dict(electricity_kw=(12, 50), gas_m3=(8, 30), day_amplitude=0.5, gas_season=0.5, weekend_factor=1.3),
    "agriculture": dict(electricity_kw=(10, 70), gas_m3=(15, 60), day_amplitude=0.25, gas_season=0.8, weekend_factor=0.95),
}

ELECTRICITY_CAPACITIES = [17, 25, 40, 63, 100, 160, 250, 400]  # kW
GAS_CAPACITIES = [6, 10, 16, 25, 40, 65]  # m3/uur

CONTACT_TOPICS = [
    ("meterstanden", "Klant vroeg naar de actuele meterstanden.", "Meterstanden doorgegeven en toegelicht."),
    ("facturatie", "Klant had een vraag over een factuur.", "Factuur toegelicht, geen afwijkingen gevonden."),
    ("storing", "Klant meldde een vermoedelijke storing in de meting.", "Storing uitgezocht en teruggekoppeld."),
    ("contractverlenging", "Klant informeerde naar verlenging van het contract.", "Verlengingsopties besproken."),
    ("tarieven", "Klant vroeg naar de actuele tarieven.", "Actuele tarieven en voorwaarden gedeeld."),
    ("verhuizing", "Klant gaf een adreswijziging/verhuizing door.", "Aansluitgegevens bijgewerkt."),
]

_ean_counter = itertools.count(1)
_coc_counter = itertools.count(1)
_contract_counter = itertools.count(1)
_invoice_counter = itertools.count(1)


def generate_company_name(used_names):
    while True:
        name = f"{random.choice(SURNAMES)} {random.choice(INDUSTRY_WORDS)} {random.choice(LEGAL_FORMS)}"
        if name not in used_names:
            used_names.add(name)
            return name


def generate_address(city=None):
    city = city or random.choice(list(CITIES))
    house_number = random.randint(1, 250)
    postal_code = f"{random.randint(1000, 9999)}{random.choice('ABCDEFGHJKLMNPRSTVWXZ')}{random.choice('ABCDEFGHJKLMNPRSTVWXZ')}"
    return f"{random.choice(STREET_NAMES)} {house_number}, {postal_code} {city}"


def generate_customer_location():
    """Kiest een plaats en geeft adres + geocoördinaten terug. Een kleine
    jitter zorgt dat klanten in dezelfde stad niet exact overlappen op de
    kaart."""
    city, (province, base_lat, base_lon) = random.choice(list(CITIES.items()))
    address = generate_address(city)
    latitude = round(base_lat + random.uniform(-0.015, 0.015), 6)
    longitude = round(base_lon + random.uniform(-0.02, 0.02), 6)
    return address, city, province, latitude, longitude


def generate_ean():
    return f"871{next(_ean_counter):015d}"


def generate_chamber_of_commerce_number():
    return f"{10000000 + next(_coc_counter):08d}"


def electricity_quarter_hour_value(profile, base_kw, timestamp):
    hour = timestamp.hour + timestamp.minute / 60
    is_weekend = timestamp.weekday() >= 5
    amplitude = profile["day_amplitude"]
    day_factor = 1 - amplitude + amplitude * math.sin(math.pi * max(0.0, min(1.0, (hour - 6) / 14)))
    weekend_factor = profile["weekend_factor"] if is_weekend else 1.0
    noise = max(0.2, random.gauss(1.0, 0.08))
    kw = base_kw * day_factor * weekend_factor * noise
    return round(max(0.0, kw * 0.25), 3)


def gas_quarter_hour_value(profile, base_m3, timestamp):
    month = timestamp.month
    season = profile["gas_season"]
    season_factor = 1 + season * math.cos(math.pi * (month - 1) / 6)
    hour = timestamp.hour
    day_factor = 0.6 + 0.4 * math.sin(math.pi * max(0.0, min(1.0, (hour - 5) / 16)))
    noise = max(0.1, random.gauss(1.0, 0.1))
    m3_per_hour = base_m3 * season_factor * day_factor * noise
    return round(max(0.0, m3_per_hour * 0.25), 3)


def feed_in_quarter_hour_value(base_kw_peak, timestamp):
    """Vereenvoudigde zonneopwekcurve: nul 's nachts, piek rond het middaguur,
    hoger in de zomer dan in de winter."""
    hour = timestamp.hour + timestamp.minute / 60
    if hour < 7 or hour > 19:
        return 0.0
    day_curve = max(0.0, math.sin(math.pi * (hour - 7) / 12))
    month = timestamp.month
    season_factor = max(0.15, math.sin(math.pi * (month - 1) / 11))
    weather = max(0.0, random.gauss(0.85, 0.25))
    kw = base_kw_peak * day_curve * season_factor * weather
    return round(max(0.0, kw * 0.25), 3)


def feed_in_month_total(base_kw_peak, year, month):
    days = calendar.monthrange(year, month)[1]
    season_factor = max(0.15, math.sin(math.pi * (month - 1) / 11))
    noise = max(0.5, random.gauss(1.0, 0.1))
    # Gemiddeld ~4 volle-lasturen per dag op jaarbasis bij een goed seizoen.
    return round(base_kw_peak * 4 * days * season_factor * noise, 1)


def month_total(type_, profile, base, year, month):
    days = calendar.monthrange(year, month)[1]
    noise = max(0.5, random.gauss(1.0, 0.1))
    if type_ == ConnectionType.electricity:
        average = base * (1 - profile["day_amplitude"] * 0.3)
        return round(average * 24 * days * 0.6 * noise, 1)
    season_factor = 1 + profile["gas_season"] * math.cos(math.pi * (month - 1) / 6)
    return round(base * 10 * days * season_factor * noise, 1)


def quarter_hour_timestamps(start_day, days, missing_days):
    for d in range(days):
        day = start_day + timedelta(days=d)
        if day in missing_days:
            continue
        for quarter_hour in range(96):
            yield datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc) + timedelta(minutes=15 * quarter_hour)


def choose_missing_days(start_day, days):
    count = random.choices([0, 1, 2], weights=[70, 20, 10])[0]
    if count == 0:
        return set()
    candidates = [start_day + timedelta(days=d) for d in range(days)]
    return set(random.sample(candidates, k=min(count, len(candidates))))


def bulk_insert(session, table, rows, batch=5000):
    for i in range(0, len(rows), batch):
        session.execute(table.insert(), rows[i:i + batch])


def generate_tariffs(session):
    """Genereert kwartier-tarieven voor supply (electricity+gas) en voor
    feed_in (alleen electricity, aanzienlijk lager dan het leveringstarief
    — zie onderzoek terugleververgoeding: saldering geldt t/m 2026, een losse,
    veel lagere vergoeding erna). Retourneert een opzoektabel
    (type, direction, timestamp) -> tariff_id zodat metingen eraan gekoppeld kunnen
    worden, plus de gekozen gemiddelde (basis)prijzen per type/direction zodat
    oudere maandmetingen (buiten het kwartier-tarievenvenster) hiermee tegen
    een representatieve prijs doorberekend kunnen worden in facturen."""
    start_day = TODAY - timedelta(days=QUARTER_HOUR_DAYS)
    tariff_rows = []
    average_supply = {}
    for type_, (low, high) in (
        (ConnectionType.electricity, (Decimal("0.18"), Decimal("0.35"))),
        (ConnectionType.gas, (Decimal("0.75"), Decimal("1.15"))),
    ):
        base_price = Decimal(str(round(random.uniform(float(low), float(high)), 4)))
        average_supply[type_] = base_price
        for timestamp in quarter_hour_timestamps(start_day, QUARTER_HOUR_DAYS, set()):
            is_night = timestamp.hour < 7 or timestamp.hour >= 23
            factor = Decimal("0.85") if (type_ == ConnectionType.electricity and is_night) else Decimal("1.0")
            noise = Decimal(str(round(random.gauss(1.0, 0.03), 4)))
            price = (base_price * factor * noise).quantize(Decimal("0.0001"))
            tariff_rows.append(dict(
                type=type_, direction=TariffDirection.supply,
                valid_from=timestamp, price_per_unit=price,
            ))

    # Terugleververgoeding: alleen electricity, €0,01-0,08 per kWh (marktbreed 2026).
    feed_in_base_price = Decimal(str(round(random.uniform(0.01, 0.08), 4)))
    average_feed_in = feed_in_base_price
    for timestamp in quarter_hour_timestamps(start_day, QUARTER_HOUR_DAYS, set()):
        noise = Decimal(str(round(random.gauss(1.0, 0.05), 4)))
        price = max(Decimal("0.001"), (feed_in_base_price * noise).quantize(Decimal("0.0001")))
        tariff_rows.append(dict(
            type=ConnectionType.electricity, direction=TariffDirection.feed_in,
            valid_from=timestamp, price_per_unit=price,
        ))

    bulk_insert(session, Tariff.__table__, tariff_rows)
    session.flush()
    print(f"  tarieven: {len(tariff_rows)} rijen (supply + feed_in)")

    lookup_table = {}
    rows = session.query(Tariff.id, Tariff.type, Tariff.direction, Tariff.valid_from).filter(
        Tariff.valid_from >= datetime.combine(start_day, datetime.min.time(), tzinfo=timezone.utc)
    ).all()
    for tariff_id, type_, direction, valid_from in rows:
        lookup_table[(type_, direction, valid_from)] = tariff_id
    return lookup_table, average_supply, average_feed_in


def generate_readings(session, connections, tariff_lookup):
    start_day = TODAY - timedelta(days=QUARTER_HOUR_DAYS)
    reading_rows = []
    for connection, profile in connections:
        is_electricity = connection.type == ConnectionType.electricity
        bandwidth = profile["electricity_kw"] if is_electricity else profile["gas_m3"]
        base = random.uniform(*bandwidth)
        unit = "kWh" if is_electricity else "m3"
        missing_days = choose_missing_days(start_day, QUARTER_HOUR_DAYS)
        solar_peak_kw = random.uniform(0.3, 0.8) * float(connection.capacity or 20) if connection.has_solar_panels else 0.0

        for timestamp in quarter_hour_timestamps(start_day, QUARTER_HOUR_DAYS, missing_days):
            value = electricity_quarter_hour_value(profile, base, timestamp) if is_electricity else gas_quarter_hour_value(profile, base, timestamp)
            tariff_id = tariff_lookup.get((connection.type, TariffDirection.supply, timestamp.replace(tzinfo=None)))
            reading_rows.append(dict(
                connection_id=connection.id, timestamp=timestamp, value=Decimal(str(value)),
                unit=unit, granularity=ReadingGranularity.quarter_hour,
                direction=ReadingDirection.consumption, tariff_id=tariff_id,
            ))
            if solar_peak_kw > 0:
                feed_in = feed_in_quarter_hour_value(solar_peak_kw, timestamp)
                if feed_in > 0:
                    feed_in_tariff_id = tariff_lookup.get(
                        (ConnectionType.electricity, TariffDirection.feed_in, timestamp.replace(tzinfo=None))
                    )
                    reading_rows.append(dict(
                        connection_id=connection.id, timestamp=timestamp, value=Decimal(str(feed_in)),
                        unit="kWh", granularity=ReadingGranularity.quarter_hour,
                        direction=ReadingDirection.feed_in, tariff_id=feed_in_tariff_id,
                    ))

        for months_back in range(1, MONTH_PERIOD + 1):
            month_index = TODAY.month - months_back
            year = TODAY.year + (month_index - 1) // 12
            month = (month_index - 1) % 12 + 1
            value = month_total(connection.type, profile, base, year, month)
            timestamp = datetime(year, month, 1, tzinfo=timezone.utc)
            reading_rows.append(dict(
                connection_id=connection.id, timestamp=timestamp, value=Decimal(str(value)),
                unit=unit, granularity=ReadingGranularity.month,
                direction=ReadingDirection.consumption, tariff_id=None,
            ))
            if solar_peak_kw > 0:
                feed_in_value = feed_in_month_total(solar_peak_kw, year, month)
                reading_rows.append(dict(
                    connection_id=connection.id, timestamp=timestamp, value=Decimal(str(feed_in_value)),
                    unit="kWh", granularity=ReadingGranularity.month,
                    direction=ReadingDirection.feed_in, tariff_id=None,
                ))

    bulk_insert(session, Reading.__table__, reading_rows)
    print(f"  metingen: {len(reading_rows)} rijen (consumption + feed_in)")


def generate_invoices(session, customer, average_supply, average_feed_in):
    """Genereert een doorlopende maandelijkse factuurhistorie: per contract één
    factuur per kalendermaand over de laatste MONTH_PERIOD maanden (zolang er
    maandmetingen voor die maand bestaan), in plaats van een handvol losse,
    willekeurige facturen. Leveringskosten en terugleververgoeding volgen uit
    het werkelijke verbruik/feed_in per aansluiting. Een volledige
    historie per klant is nodig om vragen over omzet/verbruik per maand of
    jaar zinvol te kunnen beantwoorden (zie ook seed_metadata.py)."""
    contracts = [c for a in customer.accounts for c in a.contracts]
    if not contracts:
        return
    for contract in contracts:
        if not contract.connections:
            continue
        for months_back in range(1, MONTH_PERIOD + 1):
            month_index = TODAY.month - months_back
            year = TODAY.year + (month_index - 1) // 12
            month = (month_index - 1) % 12 + 1
            period_from = date(year, month, 1)
            days_in_month = calendar.monthrange(year, month)[1]
            period_to = date(year, month, days_in_month)
            month_timestamp = datetime(year, month, 1, tzinfo=timezone.utc)

            supply_amount = Decimal("0")
            feed_in_compensation = Decimal("0")
            found_readings = False

            for connection in contract.connections:
                rows = (
                    session.query(Reading.direction, func.sum(Reading.value))
                    .filter(
                        Reading.connection_id == connection.id,
                        Reading.granularity == ReadingGranularity.month,
                        Reading.timestamp == month_timestamp,
                    )
                    .group_by(Reading.direction)
                    .all()
                )
                if not rows:
                    continue
                found_readings = True
                totals = {direction: Decimal(str(total)) for direction, total in rows if total is not None}
                consumption = totals.get(ReadingDirection.consumption, Decimal("0"))
                feed_in = totals.get(ReadingDirection.feed_in, Decimal("0"))

                supply_amount += consumption * average_supply[connection.type]
                if feed_in > 0:
                    feed_in_compensation += feed_in * average_feed_in

            if not found_readings:
                continue

            amount = supply_amount - feed_in_compensation
            invoice_date = period_to + timedelta(days=random.randint(1, 10))
            # De lopende/meest recente maand kan nog open staan of te laat zijn;
            # oudere maanden zijn vrijwel altijd al afgewikkeld.
            if months_back <= 1:
                status = random.choices(
                    [InvoiceStatus.open, InvoiceStatus.paid, InvoiceStatus.overdue],
                    weights=[60, 30, 10],
                )[0]
            else:
                status = random.choices(
                    [InvoiceStatus.paid, InvoiceStatus.overdue],
                    weights=[90, 10],
                )[0]
            session.add(Invoice(
                customer_id=customer.id,
                contract_id=contract.id,
                invoice_number=f"FA-{year}-{next(_invoice_counter):06d}",
                amount=float(amount.quantize(Decimal("0.01"))),
                period_from=period_from,
                period_to=period_to,
                date=invoice_date,
                status=status,
            ))


def generate_interactions(session, customer):
    count = random.randint(0, 5)
    for _ in range(count):
        topic, question, answer = random.choice(CONTACT_TOPICS)
        created_at = NOW - timedelta(days=random.randint(0, 180), hours=random.randint(0, 23))
        interaction = Interaction(
            customer_id=customer.id,
            session_id=f"seed-{uuid.uuid4()}",
            summary=f"{question} {answer}",
            created_at=created_at,
        )
        session.add(interaction)
        session.flush()

        messages = [
            (Sender.user, f"Goedemiddag, ik heb een vraag over {topic}."),
            (Sender.agent, "Natuurlijk, ik help u graag verder. Kunt u uw klantnummer of aansluiting noemen?"),
            (Sender.user, question),
            (Sender.agent, answer),
        ]
        if random.random() < 0.5:
            messages.append((Sender.user, "Dank u, dat is helder."))
            messages.append((Sender.agent, "Graag gedaan, fijne dag nog!"))

        for i, (sender, text) in enumerate(messages):
            session.add(InteractionMessage(
                interaction_id=interaction.id,
                sender=sender,
                text=text,
                timestamp=created_at + timedelta(minutes=2 * i),
            ))


def main():
    # Losse, direct gesloten connectie voor de check: zo blijft er geen open
    # transactie/metadata-lock op 'customer' hangen die drop_all() hieronder blokkeert.
    with engine.connect() as conn:
        bestaat_al = conn.execute(text("SHOW TABLES LIKE 'customer'")).first() is not None
        aantal_klanten = conn.execute(text("SELECT COUNT(*) FROM customer")).scalar() if bestaat_al else 0

    if aantal_klanten:
        print(f"Database bevat al {aantal_klanten} klant(en); seed overgeslagen (geen duplicaten).")
        return

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    try:

        used_names = set()
        customer_count = random.randint(15, 24)
        print(f"Genereer {customer_count} zakelijke klanten...")

        connections_with_profile = []
        customers = []

        for _ in range(customer_count):
            sector = random.choice(list(CustomerSector))
            profile = PROFILES[sector.value]
            name = generate_company_name(used_names)
            address, city, province, latitude, longitude = generate_customer_location()

            customer = Customer(
                name=name,
                chamber_of_commerce_number=generate_chamber_of_commerce_number(),
                address=address,
                city=city,
                province=province,
                latitude=latitude,
                longitude=longitude,
                created_at=NOW - timedelta(days=random.randint(30, 1500)),
                sector=sector,
            )
            session.add(customer)
            session.flush()
            customers.append(customer)

            account_count = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
            for _ in range(account_count):
                account_name = f"{customer.name.split(' ')[0]} vestiging {random.choice(['Noord', 'Zuid', 'Oost', 'West', 'Centraal'])}"
                account = Account(
                    customer_id=customer.id,
                    name=account_name,
                    cost_center=f"KP-{random.randint(100, 999)}",
                    address=generate_address(),
                )
                session.add(account)
                session.flush()

                contract_count = random.choices([1, 2], weights=[60, 40])[0]
                for _ in range(contract_count):
                    start = TODAY - timedelta(days=random.randint(60, 1200))
                    status = random.choices(
                        [ContractStatus.active, ContractStatus.ended, ContractStatus.cancelled],
                        weights=[75, 15, 10],
                    )[0]
                    end_date = None
                    if status != ContractStatus.active:
                        end_date = start + timedelta(days=random.randint(90, 800))
                    contract_type = random.choices(
                        [ContractType.dynamic, ContractType.fixed], weights=[55, 45]
                    )[0]
                    contract = Contract(
                        account_id=account.id,
                        contract_number=f"CT-{start.year}-{next(_contract_counter):06d}",
                        type=contract_type,
                        start_date=start,
                        end_date=end_date,
                        status=status,
                    )
                    session.add(contract)
                    session.flush()

                    connection_count = random.choices([1, 2, 3], weights=[45, 35, 20])[0]
                    for _ in range(connection_count):
                        type_ = random.choices(
                            [ConnectionType.electricity, ConnectionType.gas], weights=[60, 40]
                        )[0]
                        capacity = random.choice(
                            ELECTRICITY_CAPACITIES if type_ == ConnectionType.electricity else GAS_CAPACITIES
                        )
                        has_solar = type_ == ConnectionType.electricity and random.random() < 0.2
                        has_battery = has_solar and random.random() < 0.4
                        connection = Connection(
                            contract_id=contract.id,
                            ean_code=generate_ean(),
                            type=type_,
                            capacity=Decimal(str(capacity)),
                            address=account.address,
                            has_solar_panels=has_solar,
                            has_home_battery=has_battery,
                        )
                        session.add(connection)
                        session.flush()
                        connections_with_profile.append((connection, profile))

            generate_interactions(session, customer)

        session.flush()
        print(f"Aansluitingen totaal: {len(connections_with_profile)}")
        print("Genereer tarieven (supply + feed_in)...")
        tariff_lookup, average_supply, average_feed_in = generate_tariffs(session)
        print("Genereer metingen (kwartier + maand, consumption + feed_in)...")
        generate_readings(session, connections_with_profile, tariff_lookup)
        print("Genereer facturen (op basis van echte metingen)...")
        for customer in customers:
            generate_invoices(session, customer, average_supply, average_feed_in)

        session.commit()
        print("Klaar: mockdata succesvol weggeschreven.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
