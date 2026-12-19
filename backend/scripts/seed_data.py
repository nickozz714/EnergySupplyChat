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
    Aansluiting,
    AansluitingType,
    Account,
    Afzender,
    Contactmoment,
    ContactmomentBericht,
    Contract,
    ContractStatus,
    ContractType,
    Factuur,
    FactuurStatus,
    Granulariteit,
    Klant,
    KlantSector,
    Meting,
    MetingRichting,
    Tarief,
    TariefRichting,
)

NU = datetime.now(timezone.utc)
VANDAAG = NU.date()
KWARTIER_DAGEN = 30  # minstens de laatste 30 dagen, zie opdracht
MAAND_PERIODE = 12  # laatste jaar, laatste 12 volledige maanden

RECHTSVORMEN = ["B.V.", "N.V.", "V.O.F.", "Coöperatie U.A."]
NAAM_KERN = [
    "Van der Berg", "De Groot", "Jansen", "Bakker", "Visser", "Smit",
    "Meijer", "De Boer", "Mulder", "De Vries", "Peters", "Hendriks",
    "Dekker", "Brouwer", "De Wit", "Dijkstra", "Smeets", "Kuipers",
    "Verhoeven", "Timmermans", "Van Dam", "Willems",
]
BRANCHE_WOORDEN = [
    "Logistiek", "Techniek", "Bouw", "Groothandel", "Metaal", "Transport",
    "Verpakkingen", "Food", "Zorg", "Horeca", "Retail", "Energie",
    "Installatietechniek", "Kunststoffen", "Agro", "Facilitair",
]
STRAATNAMEN = [
    "Industrieweg", "Havenkade", "Handelsstraat", "Fabrieksweg", "Marktplein",
    "Nijverheidslaan", "Energieweg", "Stationsplein", "Dorpsstraat", "Kanaalweg",
]

# Plaatsen waar klanten gevestigd kunnen zijn: (provincie, lat, lon) van het
# centrum. Klantlocaties krijgen hier nog een kleine jitter overheen zodat ze
# niet allemaal exact op hetzelfde punt vallen.
PLAATSEN = {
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
# te genereren. De sleutels komen 1-op-1 overeen met KlantSector.
PROFIELEN = {
    "industrie": dict(elek_kw=(80, 400), gas_m3=(40, 150), dag_amplitude=0.15, seizoen_gas=0.3, weekend_factor=0.85),
    "kantoor": dict(elek_kw=(15, 60), gas_m3=(6, 25), dag_amplitude=0.7, seizoen_gas=0.6, weekend_factor=0.15),
    "retail": dict(elek_kw=(10, 45), gas_m3=(4, 16), dag_amplitude=0.6, seizoen_gas=0.5, weekend_factor=0.9),
    "logistiek": dict(elek_kw=(25, 120), gas_m3=(6, 20), dag_amplitude=0.3, seizoen_gas=0.4, weekend_factor=0.6),
    "horeca": dict(elek_kw=(12, 50), gas_m3=(8, 30), dag_amplitude=0.5, seizoen_gas=0.5, weekend_factor=1.3),
    "agrarisch": dict(elek_kw=(10, 70), gas_m3=(15, 60), dag_amplitude=0.25, seizoen_gas=0.8, weekend_factor=0.95),
}

ELEK_CAPACITEITEN = [17, 25, 40, 63, 100, 160, 250, 400]  # kW
GAS_CAPACITEITEN = [6, 10, 16, 25, 40, 65]  # m3/uur

CONTACT_ONDERWERPEN = [
    ("meterstanden", "Klant vroeg naar de actuele meterstanden.", "Meterstanden doorgegeven en toegelicht."),
    ("facturatie", "Klant had een vraag over een factuur.", "Factuur toegelicht, geen afwijkingen gevonden."),
    ("storing", "Klant meldde een vermoedelijke storing in de meting.", "Storing uitgezocht en teruggekoppeld."),
    ("contractverlenging", "Klant informeerde naar verlenging van het contract.", "Verlengingsopties besproken."),
    ("tarieven", "Klant vroeg naar de actuele tarieven.", "Actuele tarieven en voorwaarden gedeeld."),
    ("verhuizing", "Klant gaf een adreswijziging/verhuizing door.", "Aansluitgegevens bijgewerkt."),
]

_ean_teller = itertools.count(1)
_kvk_teller = itertools.count(1)
_contract_teller = itertools.count(1)
_factuur_teller = itertools.count(1)


def genereer_bedrijfsnaam(gebruikt):
    while True:
        naam = f"{random.choice(NAAM_KERN)} {random.choice(BRANCHE_WOORDEN)} {random.choice(RECHTSVORMEN)}"
        if naam not in gebruikt:
            gebruikt.add(naam)
            return naam


def genereer_adres(plaats=None):
    plaats = plaats or random.choice(list(PLAATSEN))
    huisnummer = random.randint(1, 250)
    postcode = f"{random.randint(1000, 9999)}{random.choice('ABCDEFGHJKLMNPRSTVWXZ')}{random.choice('ABCDEFGHJKLMNPRSTVWXZ')}"
    return f"{random.choice(STRAATNAMEN)} {huisnummer}, {postcode} {plaats}"


def genereer_klant_locatie():
    """Kiest een plaats en geeft adres + geocoördinaten terug. Een kleine
    jitter zorgt dat klanten in dezelfde stad niet exact overlappen op de
    kaart."""
    plaats, (provincie, basis_lat, basis_lon) = random.choice(list(PLAATSEN.items()))
    adres = genereer_adres(plaats)
    latitude = round(basis_lat + random.uniform(-0.015, 0.015), 6)
    longitude = round(basis_lon + random.uniform(-0.02, 0.02), 6)
    return adres, plaats, provincie, latitude, longitude


def genereer_ean():
    return f"871{next(_ean_teller):015d}"


def genereer_kvk():
    return f"{10000000 + next(_kvk_teller):08d}"


def elek_kwartier_waarde(profiel, basis_kw, tijdstip):
    uur = tijdstip.hour + tijdstip.minute / 60
    is_weekend = tijdstip.weekday() >= 5
    amplitude = profiel["dag_amplitude"]
    dagfactor = 1 - amplitude + amplitude * math.sin(math.pi * max(0.0, min(1.0, (uur - 6) / 14)))
    weekendfactor = profiel["weekend_factor"] if is_weekend else 1.0
    ruis = max(0.2, random.gauss(1.0, 0.08))
    kw = basis_kw * dagfactor * weekendfactor * ruis
    return round(max(0.0, kw * 0.25), 3)


def gas_kwartier_waarde(profiel, basis_m3, tijdstip):
    maand = tijdstip.month
    seizoen = profiel["seizoen_gas"]
    seizoenfactor = 1 + seizoen * math.cos(math.pi * (maand - 1) / 6)
    uur = tijdstip.hour
    dagfactor = 0.6 + 0.4 * math.sin(math.pi * max(0.0, min(1.0, (uur - 5) / 16)))
    ruis = max(0.1, random.gauss(1.0, 0.1))
    m3_uur = basis_m3 * seizoenfactor * dagfactor * ruis
    return round(max(0.0, m3_uur * 0.25), 3)


def teruglevering_kwartier_waarde(basis_kw_piek, tijdstip):
    """Vereenvoudigde zonneopwekcurve: nul 's nachts, piek rond het middaguur,
    hoger in de zomer dan in de winter."""
    uur = tijdstip.hour + tijdstip.minute / 60
    if uur < 7 or uur > 19:
        return 0.0
    dagcurve = max(0.0, math.sin(math.pi * (uur - 7) / 12))
    maand = tijdstip.month
    seizoenfactor = max(0.15, math.sin(math.pi * (maand - 1) / 11))
    weer = max(0.0, random.gauss(0.85, 0.25))
    kw = basis_kw_piek * dagcurve * seizoenfactor * weer
    return round(max(0.0, kw * 0.25), 3)


def teruglevering_maand_totaal(basis_kw_piek, jaar, maand):
    dagen = calendar.monthrange(jaar, maand)[1]
    seizoenfactor = max(0.15, math.sin(math.pi * (maand - 1) / 11))
    ruis = max(0.5, random.gauss(1.0, 0.1))
    # Gemiddeld ~4 volle-lasturen per dag op jaarbasis bij een goed seizoen.
    return round(basis_kw_piek * 4 * dagen * seizoenfactor * ruis, 1)


def maand_totaal(type_, profiel, basis, jaar, maand):
    dagen = calendar.monthrange(jaar, maand)[1]
    ruis = max(0.5, random.gauss(1.0, 0.1))
    if type_ == AansluitingType.elektriciteit:
        gemiddeld = basis * (1 - profiel["dag_amplitude"] * 0.3)
        return round(gemiddeld * 24 * dagen * 0.6 * ruis, 1)
    seizoenfactor = 1 + profiel["seizoen_gas"] * math.cos(math.pi * (maand - 1) / 6)
    return round(basis * 10 * dagen * seizoenfactor * ruis, 1)


def kwartier_tijdstippen(start_dag, dagen, ontbrekende_dagen):
    for d in range(dagen):
        dag = start_dag + timedelta(days=d)
        if dag in ontbrekende_dagen:
            continue
        for kwartier in range(96):
            yield datetime.combine(dag, datetime.min.time(), tzinfo=timezone.utc) + timedelta(minutes=15 * kwartier)


def kies_ontbrekende_dagen(start_dag, dagen):
    aantal = random.choices([0, 1, 2], weights=[70, 20, 10])[0]
    if aantal == 0:
        return set()
    kandidaten = [start_dag + timedelta(days=d) for d in range(dagen)]
    return set(random.sample(kandidaten, k=min(aantal, len(kandidaten))))


def bulk_insert(session, tabel, rijen, batch=5000):
    for i in range(0, len(rijen), batch):
        session.execute(tabel.insert(), rijen[i:i + batch])


def genereer_tarieven(session):
    """Genereert kwartier-tarieven voor levering (elektriciteit+gas) en voor
    teruglevering (alleen elektriciteit, aanzienlijk lager dan het leveringstarief
    — zie onderzoek terugleververgoeding: saldering geldt t/m 2026, een losse,
    veel lagere vergoeding erna). Retourneert een opzoektabel
    (type, richting, tijdstip) -> tarief_id zodat metingen eraan gekoppeld kunnen
    worden, plus de gekozen gemiddelde (basis)prijzen per type/richting zodat
    oudere maandmetingen (buiten het kwartier-tarievenvenster) hiermee tegen
    een representatieve prijs doorberekend kunnen worden in facturen."""
    start_dag = VANDAAG - timedelta(days=KWARTIER_DAGEN)
    tarief_rijen = []
    gemiddelde_levering = {}
    for type_, (laag, hoog) in (
        (AansluitingType.elektriciteit, (Decimal("0.18"), Decimal("0.35"))),
        (AansluitingType.gas, (Decimal("0.75"), Decimal("1.15"))),
    ):
        basisprijs = Decimal(str(round(random.uniform(float(laag), float(hoog)), 4)))
        gemiddelde_levering[type_] = basisprijs
        for tijdstip in kwartier_tijdstippen(start_dag, KWARTIER_DAGEN, set()):
            is_nacht = tijdstip.hour < 7 or tijdstip.hour >= 23
            factor = Decimal("0.85") if (type_ == AansluitingType.elektriciteit and is_nacht) else Decimal("1.0")
            ruis = Decimal(str(round(random.gauss(1.0, 0.03), 4)))
            prijs = (basisprijs * factor * ruis).quantize(Decimal("0.0001"))
            tarief_rijen.append(dict(
                type=type_, richting=TariefRichting.levering,
                geldig_vanaf=tijdstip, prijs_per_eenheid=prijs,
            ))

    # Terugleververgoeding: alleen elektriciteit, €0,01-0,08 per kWh (marktbreed 2026).
    terug_basisprijs = Decimal(str(round(random.uniform(0.01, 0.08), 4)))
    gemiddelde_teruglevering = terug_basisprijs
    for tijdstip in kwartier_tijdstippen(start_dag, KWARTIER_DAGEN, set()):
        ruis = Decimal(str(round(random.gauss(1.0, 0.05), 4)))
        prijs = max(Decimal("0.001"), (terug_basisprijs * ruis).quantize(Decimal("0.0001")))
        tarief_rijen.append(dict(
            type=AansluitingType.elektriciteit, richting=TariefRichting.teruglevering,
            geldig_vanaf=tijdstip, prijs_per_eenheid=prijs,
        ))

    bulk_insert(session, Tarief.__table__, tarief_rijen)
    session.flush()
    print(f"  tarieven: {len(tarief_rijen)} rijen (levering + teruglevering)")

    opzoektabel = {}
    rijen = session.query(Tarief.id, Tarief.type, Tarief.richting, Tarief.geldig_vanaf).filter(
        Tarief.geldig_vanaf >= datetime.combine(start_dag, datetime.min.time(), tzinfo=timezone.utc)
    ).all()
    for tarief_id, type_, richting, geldig_vanaf in rijen:
        opzoektabel[(type_, richting, geldig_vanaf)] = tarief_id
    return opzoektabel, gemiddelde_levering, gemiddelde_teruglevering


def genereer_metingen(session, aansluitingen, tarief_opzoektabel):
    start_dag = VANDAAG - timedelta(days=KWARTIER_DAGEN)
    meting_rijen = []
    for aansluiting, profiel in aansluitingen:
        is_elek = aansluiting.type == AansluitingType.elektriciteit
        bandbreedte = profiel["elek_kw"] if is_elek else profiel["gas_m3"]
        basis = random.uniform(*bandbreedte)
        eenheid = "kWh" if is_elek else "m3"
        ontbrekende_dagen = kies_ontbrekende_dagen(start_dag, KWARTIER_DAGEN)
        zon_piek_kw = random.uniform(0.3, 0.8) * float(aansluiting.capaciteit or 20) if aansluiting.heeft_zonnepanelen else 0.0

        for tijdstip in kwartier_tijdstippen(start_dag, KWARTIER_DAGEN, ontbrekende_dagen):
            waarde = elek_kwartier_waarde(profiel, basis, tijdstip) if is_elek else gas_kwartier_waarde(profiel, basis, tijdstip)
            tarief_id = tarief_opzoektabel.get((aansluiting.type, TariefRichting.levering, tijdstip.replace(tzinfo=None)))
            meting_rijen.append(dict(
                aansluiting_id=aansluiting.id, tijdstip=tijdstip, waarde=Decimal(str(waarde)),
                eenheid=eenheid, granulariteit=Granulariteit.kwartier,
                richting=MetingRichting.verbruik, tarief_id=tarief_id,
            ))
            if zon_piek_kw > 0:
                teruglevering = teruglevering_kwartier_waarde(zon_piek_kw, tijdstip)
                if teruglevering > 0:
                    terug_tarief_id = tarief_opzoektabel.get(
                        (AansluitingType.elektriciteit, TariefRichting.teruglevering, tijdstip.replace(tzinfo=None))
                    )
                    meting_rijen.append(dict(
                        aansluiting_id=aansluiting.id, tijdstip=tijdstip, waarde=Decimal(str(teruglevering)),
                        eenheid="kWh", granulariteit=Granulariteit.kwartier,
                        richting=MetingRichting.teruglevering, tarief_id=terug_tarief_id,
                    ))

        for terug in range(1, MAAND_PERIODE + 1):
            maand_index = VANDAAG.month - terug
            jaar = VANDAAG.year + (maand_index - 1) // 12
            maand = (maand_index - 1) % 12 + 1
            waarde = maand_totaal(aansluiting.type, profiel, basis, jaar, maand)
            tijdstip = datetime(jaar, maand, 1, tzinfo=timezone.utc)
            meting_rijen.append(dict(
                aansluiting_id=aansluiting.id, tijdstip=tijdstip, waarde=Decimal(str(waarde)),
                eenheid=eenheid, granulariteit=Granulariteit.maand,
                richting=MetingRichting.verbruik, tarief_id=None,
            ))
            if zon_piek_kw > 0:
                terug_waarde = teruglevering_maand_totaal(zon_piek_kw, jaar, maand)
                meting_rijen.append(dict(
                    aansluiting_id=aansluiting.id, tijdstip=tijdstip, waarde=Decimal(str(terug_waarde)),
                    eenheid="kWh", granulariteit=Granulariteit.maand,
                    richting=MetingRichting.teruglevering, tarief_id=None,
                ))

    bulk_insert(session, Meting.__table__, meting_rijen)
    print(f"  metingen: {len(meting_rijen)} rijen (verbruik + teruglevering)")


def genereer_facturen(session, klant, gemiddelde_levering, gemiddelde_teruglevering):
    """Genereert een doorlopende maandelijkse factuurhistorie: per contract één
    factuur per kalendermaand over de laatste MAAND_PERIODE maanden (zolang er
    maandmetingen voor die maand bestaan), in plaats van een handvol losse,
    willekeurige facturen. Leveringskosten en terugleververgoeding volgen uit
    het werkelijke verbruik/teruglevering per aansluiting. Een volledige
    historie per klant is nodig om vragen over omzet/verbruik per maand of
    jaar zinvol te kunnen beantwoorden (zie ook seed_metadata.py)."""
    contracten = [c for a in klant.accounts for c in a.contracten]
    if not contracten:
        return
    for contract in contracten:
        if not contract.aansluitingen:
            continue
        for terug in range(1, MAAND_PERIODE + 1):
            maand_index = VANDAAG.month - terug
            jaar = VANDAAG.year + (maand_index - 1) // 12
            maand = (maand_index - 1) % 12 + 1
            periode_van = date(jaar, maand, 1)
            dagen_in_maand = calendar.monthrange(jaar, maand)[1]
            periode_tot = date(jaar, maand, dagen_in_maand)
            maand_tijdstip = datetime(jaar, maand, 1, tzinfo=timezone.utc)

            levering_bedrag = Decimal("0")
            teruglever_vergoeding = Decimal("0")
            gevonden_metingen = False

            for aansluiting in contract.aansluitingen:
                rijen = (
                    session.query(Meting.richting, func.sum(Meting.waarde))
                    .filter(
                        Meting.aansluiting_id == aansluiting.id,
                        Meting.granulariteit == Granulariteit.maand,
                        Meting.tijdstip == maand_tijdstip,
                    )
                    .group_by(Meting.richting)
                    .all()
                )
                if not rijen:
                    continue
                gevonden_metingen = True
                totalen = {richting: Decimal(str(totaal)) for richting, totaal in rijen if totaal is not None}
                verbruik = totalen.get(MetingRichting.verbruik, Decimal("0"))
                teruglevering = totalen.get(MetingRichting.teruglevering, Decimal("0"))

                levering_bedrag += verbruik * gemiddelde_levering[aansluiting.type]
                if teruglevering > 0:
                    teruglever_vergoeding += teruglevering * gemiddelde_teruglevering

            if not gevonden_metingen:
                continue

            bedrag = levering_bedrag - teruglever_vergoeding
            datum = periode_tot + timedelta(days=random.randint(1, 10))
            # De lopende/meest recente maand kan nog open staan of te laat zijn;
            # oudere maanden zijn vrijwel altijd al afgewikkeld.
            if terug <= 1:
                status = random.choices(
                    [FactuurStatus.open, FactuurStatus.betaald, FactuurStatus.te_laat],
                    weights=[60, 30, 10],
                )[0]
            else:
                status = random.choices(
                    [FactuurStatus.betaald, FactuurStatus.te_laat],
                    weights=[90, 10],
                )[0]
            session.add(Factuur(
                klant_id=klant.id,
                contract_id=contract.id,
                factuurnummer=f"FA-{jaar}-{next(_factuur_teller):06d}",
                bedrag=float(bedrag.quantize(Decimal("0.01"))),
                periode_van=periode_van,
                periode_tot=periode_tot,
                datum=datum,
                status=status,
            ))


def genereer_contactmomenten(session, klant):
    aantal = random.randint(0, 5)
    for _ in range(aantal):
        onderwerp, vraag, antwoord = random.choice(CONTACT_ONDERWERPEN)
        aangemaakt_op = NU - timedelta(days=random.randint(0, 180), hours=random.randint(0, 23))
        contactmoment = Contactmoment(
            klant_id=klant.id,
            sessie_id=f"seed-{uuid.uuid4()}",
            samenvatting=f"{vraag} {antwoord}",
            aangemaakt_op=aangemaakt_op,
        )
        session.add(contactmoment)
        session.flush()

        berichten = [
            (Afzender.gebruiker, f"Goedemiddag, ik heb een vraag over {onderwerp}."),
            (Afzender.agent, "Natuurlijk, ik help u graag verder. Kunt u uw klantnummer of aansluiting noemen?"),
            (Afzender.gebruiker, vraag),
            (Afzender.agent, antwoord),
        ]
        if random.random() < 0.5:
            berichten.append((Afzender.gebruiker, "Dank u, dat is helder."))
            berichten.append((Afzender.agent, "Graag gedaan, fijne dag nog!"))

        for i, (afzender, tekst) in enumerate(berichten):
            session.add(ContactmomentBericht(
                contactmoment_id=contactmoment.id,
                afzender=afzender,
                tekst=tekst,
                tijdstip=aangemaakt_op + timedelta(minutes=2 * i),
            ))


def main():
    # Losse, direct gesloten connectie voor de check: zo blijft er geen open
    # transactie/metadata-lock op 'klant' hangen die drop_all() hieronder blokkeert.
    with engine.connect() as conn:
        bestaat_al = conn.execute(text("SHOW TABLES LIKE 'klant'")).first() is not None
        aantal_klanten = conn.execute(text("SELECT COUNT(*) FROM klant")).scalar() if bestaat_al else 0

    if aantal_klanten:
        print(f"Database bevat al {aantal_klanten} klant(en); seed overgeslagen (geen duplicaten).")
        return

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    try:

        gebruikte_namen = set()
        n_klanten = random.randint(15, 24)
        print(f"Genereer {n_klanten} zakelijke klanten...")

        aansluitingen_met_profiel = []
        klanten = []

        for _ in range(n_klanten):
            sector = random.choice(list(KlantSector))
            profiel = PROFIELEN[sector.value]
            naam = genereer_bedrijfsnaam(gebruikte_namen)
            adres, plaats, provincie, latitude, longitude = genereer_klant_locatie()

            klant = Klant(
                naam=naam,
                kvk_nummer=genereer_kvk(),
                adres=adres,
                plaats=plaats,
                provincie=provincie,
                latitude=latitude,
                longitude=longitude,
                aangemaakt_op=NU - timedelta(days=random.randint(30, 1500)),
                sector=sector,
            )
            session.add(klant)
            session.flush()
            klanten.append(klant)

            aantal_accounts = random.choices([1, 2, 3], weights=[50, 30, 20])[0]
            for _ in range(aantal_accounts):
                account_naam = f"{klant.naam.split(' ')[0]} vestiging {random.choice(['Noord', 'Zuid', 'Oost', 'West', 'Centraal'])}"
                account = Account(
                    klant_id=klant.id,
                    naam=account_naam,
                    kostenplaats=f"KP-{random.randint(100, 999)}",
                    adres=genereer_adres(),
                )
                session.add(account)
                session.flush()

                aantal_contracten = random.choices([1, 2], weights=[60, 40])[0]
                for _ in range(aantal_contracten):
                    start = VANDAAG - timedelta(days=random.randint(60, 1200))
                    status = random.choices(
                        [ContractStatus.actief, ContractStatus.beeindigd, ContractStatus.opgezegd],
                        weights=[75, 15, 10],
                    )[0]
                    einddatum = None
                    if status != ContractStatus.actief:
                        einddatum = start + timedelta(days=random.randint(90, 800))
                    contract_type = random.choices(
                        [ContractType.dynamisch, ContractType.vast], weights=[55, 45]
                    )[0]
                    contract = Contract(
                        account_id=account.id,
                        contractnummer=f"CT-{start.year}-{next(_contract_teller):06d}",
                        type=contract_type,
                        startdatum=start,
                        einddatum=einddatum,
                        status=status,
                    )
                    session.add(contract)
                    session.flush()

                    aantal_aansluitingen = random.choices([1, 2, 3], weights=[45, 35, 20])[0]
                    for _ in range(aantal_aansluitingen):
                        type_ = random.choices(
                            [AansluitingType.elektriciteit, AansluitingType.gas], weights=[60, 40]
                        )[0]
                        capaciteit = random.choice(
                            ELEK_CAPACITEITEN if type_ == AansluitingType.elektriciteit else GAS_CAPACITEITEN
                        )
                        heeft_zon = type_ == AansluitingType.elektriciteit and random.random() < 0.2
                        heeft_batterij = heeft_zon and random.random() < 0.4
                        aansluiting = Aansluiting(
                            contract_id=contract.id,
                            ean_code=genereer_ean(),
                            type=type_,
                            capaciteit=Decimal(str(capaciteit)),
                            adres=account.adres,
                            heeft_zonnepanelen=heeft_zon,
                            heeft_thuisbatterij=heeft_batterij,
                        )
                        session.add(aansluiting)
                        session.flush()
                        aansluitingen_met_profiel.append((aansluiting, profiel))

            genereer_contactmomenten(session, klant)

        session.flush()
        print(f"Aansluitingen totaal: {len(aansluitingen_met_profiel)}")
        print("Genereer tarieven (levering + teruglevering)...")
        tarief_opzoektabel, gemiddelde_levering, gemiddelde_teruglevering = genereer_tarieven(session)
        print("Genereer metingen (kwartier + maand, verbruik + teruglevering)...")
        genereer_metingen(session, aansluitingen_met_profiel, tarief_opzoektabel)
        print("Genereer facturen (op basis van echte metingen)...")
        for klant in klanten:
            genereer_facturen(session, klant, gemiddelde_levering, gemiddelde_teruglevering)

        session.commit()
        print("Klaar: mockdata succesvol weggeschreven.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
