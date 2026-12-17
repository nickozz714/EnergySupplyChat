"""Chat-agent-service (Core/Services).

Beantwoordt een natuurlijke-taalvraag via de txt-to-sql pipeline uit
ARCHITECTUUR.md: (1) relevante tabellen kiezen op basis van TabelMetadata,
(2) KolomMetadata + VoorbeeldVraag van die tabellen ophalen, (3) een
SELECT-query laten genereren, (4) die query door de SQL-veiligheidscontrole
halen, (5) uitvoeren via de Repository met een read-only databasepad, (6) het
resultaat laten omzetten naar tekst/tabel/grafiekdata.

Kent bewust geen HTTP- of MCP-objecten: `beantwoord_vraag` is aanroepbaar met
alleen een vraagstring, zodat zowel de API- als de MCP-laag (ENER-8/ENER-9)
hem ongewijzigd kunnen gebruiken. De optionele `provider`-parameter bestaat
voor dependency injection in tests (een echte ANTHROPIC_API_KEY is niet nodig
om de pijplijn te testen) en is geen FastAPI/MCP-specifiek object.

`verwerk_chatvraag` is de ENER-8/ENER-9-ingang: roept `beantwoord_vraag` aan
en legt de sessie daarna vast als Contactmoment (met AI-samenvatting) plus de
losse berichten in ContactmomentBericht, via de Repository. Dit is de enige
Core-service die de API- en MCP-router voor chat aanroepen; de persistentie
zit bewust hier en niet in de routers, zodat die dun blijven.
"""
import json
import re

from app.core.components import metadata_opzoeker
from app.core.components.ai_provider import AIProvider, AnthropicProvider
from app.core.components.sql_veiligheid import OnveiligeQueryError, controleer_select_query
from app.core.db import SessionLocal
from app.core.models import Afzender
from app.core.repository import chat_repository
from app.core.schemas.chat import ChatAntwoord

MAX_VOORBEELDVRAGEN = 10
AGENT_INSTRUCTIE_FALLBACK = (
    "Je bent de chatassistent van EnergySupplyChat. Beantwoord vragen uitsluitend "
    "op basis van gegevens die daadwerkelijk in de database staan."
)

_FENCE_PATROON = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)


def beantwoord_vraag(vraag: str, klant_id: int | None = None, provider: AIProvider | None = None) -> ChatAntwoord:
    provider = provider or AnthropicProvider()

    with SessionLocal() as session:
        instructie = chat_repository.haal_actieve_agent_instructie(session)
        systeemprompt = instructie.instructie if instructie else AGENT_INSTRUCTIE_FALLBACK

        # 1. Relevante tabellen laten kiezen.
        alle_tabellen = chat_repository.haal_tabel_metadata(session)
        bekende_tabelnamen = [t.tabelnaam for t in alle_tabellen]
        tabelkeuze_antwoord = provider.vraag(
            systeem=systeemprompt,
            gebruikersbericht=_tabelkeuze_prompt(vraag, alle_tabellen),
        )
        gekozen_tabellen = metadata_opzoeker.parse_tabelselectie(tabelkeuze_antwoord, bekende_tabelnamen)

        # 2. Kolommen van de gekozen tabellen + voorbeeldvragen ophalen.
        kolommen = chat_repository.haal_kolom_metadata_voor_tabellen(session, gekozen_tabellen)
        voorbeeldvragen = chat_repository.haal_voorbeeldvragen(session, MAX_VOORBEELDVRAGEN)

        # 3. SQL-query laten genereren, desgewenst gescopet tot één klant.
        sql_antwoord = provider.vraag(
            systeem=systeemprompt,
            gebruikersbericht=_sql_generatie_prompt(vraag, kolommen, voorbeeldvragen, klant_id),
        )

    # 4. Veiligheidscontrole — een afgekeurde query wordt nooit uitgevoerd.
    try:
        veilige_sql = controleer_select_query(_strip_fences(sql_antwoord))
    except OnveiligeQueryError as fout:
        return ChatAntwoord(
            tekst=f"Ik kan deze vraag niet veilig beantwoorden: {fout}",
        )

    # 5. Uitvoeren via de Repository, met een read-only databasepad.
    kolomnamen, rijen = chat_repository.voer_veilige_select_uit(veilige_sql)

    # 6. Resultaat laten omzetten naar tekst, eventueel tabel/grafiekdata.
    eindantwoord_ruw = provider.vraag(
        systeem=systeemprompt,
        gebruikersbericht=_antwoord_prompt(vraag, kolomnamen, rijen),
    )
    return _parse_eindantwoord(eindantwoord_ruw, kolomnamen, rijen, veilige_sql)


def verwerk_chatvraag(
    vraag: str,
    sessie_id: str,
    klant_id: int | None = None,
    provider: AIProvider | None = None,
) -> ChatAntwoord:
    """Beantwoordt de vraag en legt de sessie vast als Contactmoment.

    Een vervolgvraag met dezelfde `sessie_id` wordt aan het bestaande
    Contactmoment toegevoegd (geen nieuw contactmoment); de eerste vraag van
    een sessie maakt er één aan, met `klant_id` indien gegeven.
    """
    provider = provider or AnthropicProvider()
    antwoord = beantwoord_vraag(vraag, klant_id=klant_id, provider=provider)

    with SessionLocal() as session:
        contactmoment = chat_repository.haal_contactmoment_bij_sessie(session, sessie_id)
        if contactmoment is None:
            contactmoment = chat_repository.maak_contactmoment(session, sessie_id, klant_id)

        chat_repository.voeg_bericht_toe(session, contactmoment, Afzender.gebruiker, vraag)
        chat_repository.voeg_bericht_toe(session, contactmoment, Afzender.agent, antwoord.tekst)

        instructie = chat_repository.haal_actieve_agent_instructie(session)
        systeemprompt = instructie.instructie if instructie else AGENT_INSTRUCTIE_FALLBACK
        alle_berichten = [(b.afzender.value, b.tekst) for b in contactmoment.berichten]
        samenvatting = provider.vraag(
            systeem=systeemprompt,
            gebruikersbericht=_samenvatting_prompt(alle_berichten),
        ).strip()
        chat_repository.werk_samenvatting_bij(session, contactmoment, samenvatting)

        session.commit()
        antwoord.contactmoment_id = contactmoment.id

    return antwoord


def _strip_fences(tekst: str) -> str:
    return _FENCE_PATROON.sub("", tekst.strip()).strip()


def _tabelkeuze_prompt(vraag: str, alle_tabellen) -> str:
    tabellen_tekst = metadata_opzoeker.formatteer_tabellen(alle_tabellen)
    return (
        f"Beschikbare tabellen:\n{tabellen_tekst}\n\n"
        f"Vraag van de gebruiker: {vraag}\n\n"
        "Welke tabellen zijn relevant om deze vraag te beantwoorden? Antwoord "
        'UITSLUITEND met geldige JSON: {"tabellen": ["tabelnaam", ...]}, zonder '
        "markdown-fences, en gebruik alleen namen uit de lijst hierboven."
    )


def _sql_generatie_prompt(vraag: str, kolommen, voorbeeldvragen, klant_id: int | None = None) -> str:
    kolommen_tekst = metadata_opzoeker.formatteer_kolommen(kolommen)
    voorbeelden_tekst = metadata_opzoeker.formatteer_voorbeeldvragen(voorbeeldvragen)
    scope_instructie = ""
    if klant_id is not None:
        scope_instructie = (
            f"\n\nDeze vraag gaat uitsluitend over de klant met klant_id = {klant_id}. "
            "Beperk de query tot deze klant: filter rechtstreeks op klant_id als de "
            "tabel die kolom heeft, of join naar de tabel die dat wel heeft als dat "
            "niet zo is. Geef nooit gegevens van andere klanten terug."
        )
    return (
        f"Kolommen van de relevante tabellen:\n{kolommen_tekst}\n\n"
        f"Voorbeeldvragen met bijbehorende SQL:\n{voorbeelden_tekst}\n\n"
        f"Vraag van de gebruiker: {vraag}{scope_instructie}\n\n"
        "Schrijf een enkele MySQL SELECT-query die deze vraag beantwoordt. "
        "Antwoord UITSLUITEND met de SQL-query, zonder uitleg en zonder "
        "markdown-fences."
    )


def _antwoord_prompt(vraag: str, kolomnamen: list[str], rijen: list[tuple]) -> str:
    rijen_als_dicts = [dict(zip(kolomnamen, rij)) for rij in rijen]
    data_json = json.dumps(rijen_als_dicts, default=str, ensure_ascii=False)
    return (
        f"Vraag van de gebruiker: {vraag}\n\n"
        f"Queryresultaat (kolommen: {kolomnamen}):\n{data_json}\n\n"
        "Antwoord UITSLUITEND met geldige JSON, zonder markdown-fences, in dit "
        'formaat: {"tekst": "<antwoord in lopende tekst>", "tabel": true of '
        "false (toon het resultaat als tabel), \"grafiek\": null of "
        '{"labels": [...], "waarden": [...], "eenheid": "<eenheid>"} (alleen '
        "vullen bij een vraag over een reeks/trend in de tijd)."
    )


def _samenvatting_prompt(berichten: list[tuple[str, str]]) -> str:
    gesprek = "\n".join(f"{afzender}: {tekst}" for afzender, tekst in berichten)
    return (
        f"Gesprek tot nu toe in dit klantcontact:\n{gesprek}\n\n"
        "Vat dit klantcontact samen in maximaal twee zinnen, voor intern gebruik "
        "door een medewerker. Antwoord UITSLUITEND met de samenvattingstekst, "
        "zonder aanhef, zonder markdown-fences."
    )


def _parse_eindantwoord(
    antwoord: str, kolomnamen: list[str], rijen: list[tuple], sql: str
) -> ChatAntwoord:
    try:
        data = json.loads(_strip_fences(antwoord))
    except json.JSONDecodeError:
        return ChatAntwoord(tekst=antwoord.strip(), sql=sql)

    tekst = data.get("tekst") or antwoord.strip()

    tabel = None
    if data.get("tabel"):
        ruwe_tabel = [dict(zip(kolomnamen, rij)) for rij in rijen]
        tabel = json.loads(json.dumps(ruwe_tabel, default=str, ensure_ascii=False))

    grafiek = data.get("grafiek") or None

    return ChatAntwoord(tekst=tekst, tabel=tabel, grafiek=grafiek, sql=sql)
