"""Mock-datagenerator voor EnergySupplyChat (ENER-3).

Vult een lege database met realistische zakelijke energieklanten: klanten,
accounts, contracten, aansluitingen, kwartier- en maandmetingen, kwartier-
tarieven, facturen en contactmomenten.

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
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text  # noqa: E402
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
    Factuur,
    FactuurStatus,
    Granulariteit,
    Klant,
    Meting,
    Tarief,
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


def genereer_adres():
    return f"{random.choice(STRAATNAMEN)} {random.randint(1, 250)}, {random.randint(1000, 9999)} {random.choice('ABCDEFGHJKLMNPRSTVWXZ')}{random.choice('ABCDEFGHJKLMNPRSTVWXZ')} {random.choice(['Rotterdam', 'Utrecht', 'Eindhoven', 'Groningen', 'Tilburg', 'Arnhem', 'Zwolle', 'Breda'])}"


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


def genereer_metingen_en_tarieven(session, aansluitingen):
    start_dag = VANDAAG - timedelta(days=KWARTIER_DAGEN)
    meting_rijen = []
    for aansluiting, profiel in aansluitingen:
        is_elek = aansluiting.type == AansluitingType.elektriciteit
        bandbreedte = profiel["elek_kw"] if is_elek else profiel["gas_m3"]
        basis = random.uniform(*bandbreedte)
        eenheid = "kWh" if is_elek else "m3"
        ontbrekende_dagen = kies_ontbrekende_dagen(start_dag, KWARTIER_DAGEN)

        for tijdstip in kwartier_tijdstippen(start_dag, KWARTIER_DAGEN, ontbrekende_dagen):
            waarde = elek_kwartier_waarde(profiel, basis, tijdstip) if is_elek else gas_kwartier_waarde(profiel, basis, tijdstip)
            meting_rijen.append(dict(
                aansluiting_id=aansluiting.id, tijdstip=tijdstip, waarde=Decimal(str(waarde)),
                eenheid=eenheid, granulariteit=Granulariteit.kwartier,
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
            ))

    bulk_insert(session, Meting.__table__, meting_rijen)
    print(f"  metingen: {len(meting_rijen)} rijen")

    tarief_rijen = []
    for type_, (laag, hoog) in (
        (AansluitingType.elektriciteit, (Decimal("0.18"), Decimal("0.35"))),
        (AansluitingType.gas, (Decimal("0.75"), Decimal("1.15"))),
    ):
        basisprijs = Decimal(str(round(random.uniform(float(laag), float(hoog)), 4)))
        for tijdstip in kwartier_tijdstippen(start_dag, KWARTIER_DAGEN, set()):
            is_nacht = tijdstip.hour < 7 or tijdstip.hour >= 23
            factor = Decimal("0.85") if (type_ == AansluitingType.elektriciteit and is_nacht) else Decimal("1.0")
            ruis = Decimal(str(round(random.gauss(1.0, 0.03), 4)))
            prijs = (basisprijs * factor * ruis).quantize(Decimal("0.0001"))
            tarief_rijen.append(dict(type=type_, geldig_vanaf=tijdstip, prijs_per_eenheid=prijs))

    bulk_insert(session, Tarief.__table__, tarief_rijen)
    print(f"  tarieven: {len(tarief_rijen)} rijen")


def genereer_facturen(session, klant):
    aantal = random.randint(0, 3)
    contracten = [c for a in klant.accounts for c in a.contracten]
    for _ in range(aantal):
        contract = random.choice(contracten) if contracten and random.random() < 0.8 else None
        datum = VANDAAG - timedelta(days=random.randint(0, 365))
        status = random.choices(
            [FactuurStatus.open, FactuurStatus.betaald, FactuurStatus.te_laat],
            weights=[30, 60, 10],
        )[0]
        session.add(Factuur(
            klant_id=klant.id,
            contract_id=contract.id if contract else None,
            factuurnummer=f"FA-{datum.year}-{next(_factuur_teller):06d}",
            bedrag=Decimal(str(round(random.uniform(250, 18000), 2))),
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

        for _ in range(n_klanten):
            profiel_naam = random.choice(list(PROFIELEN.keys()))
            profiel = PROFIELEN[profiel_naam]
            klant = Klant(
                naam=genereer_bedrijfsnaam(gebruikte_namen),
                kvk_nummer=genereer_kvk(),
                adres=genereer_adres(),
                aangemaakt_op=NU - timedelta(days=random.randint(30, 1500)),
            )
            session.add(klant)
            session.flush()

            for _ in range(random.choices([1, 2, 3], weights=[50, 30, 20])[0]):
                account = Account(
                    klant_id=klant.id,
                    naam=f"{klant.naam.split(' ')[0]} vestiging {random.choice(['Noord', 'Zuid', 'Oost', 'West', 'Centraal'])}",
                    kostenplaats=f"KP-{random.randint(100, 999)}",
                    adres=genereer_adres(),
                )
                session.add(account)
                session.flush()

                for _ in range(random.choices([1, 2], weights=[60, 40])[0]):
                    start = VANDAAG - timedelta(days=random.randint(60, 1200))
                    status = random.choices(
                        [ContractStatus.actief, ContractStatus.beeindigd, ContractStatus.opgezegd],
                        weights=[75, 15, 10],
                    )[0]
                    einddatum = None
                    if status != ContractStatus.actief:
                        einddatum = start + timedelta(days=random.randint(90, 800))
                    contract = Contract(
                        account_id=account.id,
                        contractnummer=f"CT-{start.year}-{next(_contract_teller):06d}",
                        startdatum=start,
                        einddatum=einddatum,
                        status=status,
                    )
                    session.add(contract)
                    session.flush()

                    for _ in range(random.choices([1, 2, 3], weights=[45, 35, 20])[0]):
                        type_ = random.choices(
                            [AansluitingType.elektriciteit, AansluitingType.gas], weights=[60, 40]
                        )[0]
                        capaciteit = random.choice(ELEK_CAPACITEITEN if type_ == AansluitingType.elektriciteit else GAS_CAPACITEITEN)
                        aansluiting = Aansluiting(
                            contract_id=contract.id,
                            ean_code=genereer_ean(),
                            type=type_,
                            capaciteit=Decimal(str(capaciteit)),
                            adres=account.adres,
                        )
                        session.add(aansluiting)
                        session.flush()
                        aansluitingen_met_profiel.append((aansluiting, profiel))

            genereer_facturen(session, klant)
            genereer_contactmomenten(session, klant)

        session.flush()
        print(f"Aansluitingen totaal: {len(aansluitingen_met_profiel)}")
        print("Genereer metingen (kwartier + maand) en tarieven...")
        genereer_metingen_en_tarieven(session, aansluitingen_met_profiel)

        session.commit()
        print("Klaar: mockdata succesvol weggeschreven.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
