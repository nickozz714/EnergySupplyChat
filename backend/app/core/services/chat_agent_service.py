"""Chat-agent-service (Core/Services).

Beantwoordt een natuurlijke-taalvraag via de txt-to-sql pipeline uit
ARCHITECTUUR.md: (1) relevante tabellen kiezen op basis van metadata,
(2) ColumnMetadata + ExampleQuestion van die tabellen ophalen, (3) een
SELECT-query laten genereren, (4) die query door de SQL-veiligheidscontrole
halen, (5) uitvoeren via de Repository met een read-only databasepad, (6) het
resultaat laten omzetten naar tekst/tabel/grafiekdata.

Een vervolgvraag binnen dezelfde sessie krijgt de eerdere berichten van de
Interaction als `history` mee in alle drie de LLM-aanroepen, zodat
verwijzingen ("en vorige maand?", "en zijn adres?") correct worden opgelost;
zonder dat was elke vraag volledig op zichzelf staand.

Kent bewust geen HTTP- of MCP-objecten: `answer_question` is aanroepbaar met
alleen een vraagstring, zodat zowel de API- als de MCP-laag (ENER-8/ENER-9)
hem ongewijzigd kunnen gebruiken. De optionele `provider`-parameter bestaat
voor dependency injection in tests (een echte ANTHROPIC_API_KEY is niet nodig
om de pijplijn te testen) en is geen FastAPI/MCP-specifiek object.

`process_chat_question` is de ENER-8/ENER-9-ingang: roept `answer_question` aan
en legt de sessie daarna vast als Interaction (met AI-samenvatting) plus de
losse berichten in InteractionMessage, via de Repository. Dit is de enige
plek die de API- en MCP-router voor chat aanroepen; de persistentie zit
bewust hier en niet in de routers, zodat die dun blijven.
"""
import json
import re

from app.core.components import metadata_lookup
from app.core.components.ai_provider import AIProvider, AnthropicProvider
from app.core.components.sql_safety import UnsafeQueryError, validate_select_query
from sqlalchemy.exc import SQLAlchemyError
from app.core.db import SessionLocal
from app.core.models import Sender
from app.core.repository import chat_repository
from app.core.schemas.chat import ChatAnswer

MAX_EXAMPLE_QUESTIONS = 10
AGENT_INSTRUCTION_FALLBACK = (
    "Je bent de chatassistent van EnergySupplyChat. Beantwoord vragen uitsluitend "
    "op basis van gegevens die daadwerkelijk in de database staan."
)

_FENCE_PATTERN = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)


def answer_question(
    question: str,
    customer_id: int | None = None,
    history: list[tuple[str, str]] | None = None,
    provider: AIProvider | None = None,
) -> ChatAnswer:
    provider = provider or AnthropicProvider()
    history = history or []

    with SessionLocal() as session:
        instruction = chat_repository.get_active_agent_instruction(session)
        system_prompt = instruction.instruction if instruction else AGENT_INSTRUCTION_FALLBACK

        # 1. Relevante tabellen laten kiezen.
        all_tables = chat_repository.get_table_metadata(session)
        known_table_names = [t.table_name for t in all_tables]
        table_selection_answer = provider.ask(
            system=system_prompt,
            user_message=_table_selection_prompt(question, all_tables, history),
        )
        chosen_tables = metadata_lookup.parse_table_selection(table_selection_answer, known_table_names)

        # 2. Kolommen van de gekozen tabellen + voorbeeldvragen ophalen.
        columns = chat_repository.get_column_metadata_for_tables(session, chosen_tables)
        example_questions = chat_repository.get_example_questions(session, MAX_EXAMPLE_QUESTIONS)

        # 3. SQL-query laten genereren, desgewenst gescoped tot één klant.
        sql_answer = provider.ask(
            system=system_prompt,
            user_message=_sql_generation_prompt(question, columns, example_questions, customer_id, history),
        )

    # 4. Veiligheidscontrole — een afgekeurde query wordt nooit uitgevoerd. Het
    # taalmodel stelt de query zelf samen (niet beperkt tot de voorbeeldvragen);
    # lukt dat niet in één keer, dan krijgt het één herkansing met de concrete
    # afkeuringsreden erbij, zodat een incidentele misser niet meteen als
    # technische foutmelding bij de gebruiker terechtkomt.
    try:
        safe_sql = validate_select_query(_strip_fences(sql_answer))
    except UnsafeQueryError as fout:
        herkansing_ruw = provider.ask(
            system=system_prompt,
            user_message=_sql_retry_prompt(
                question, columns, example_questions, customer_id, history, sql_answer, str(fout)
            ),
        )
        try:
            safe_sql = validate_select_query(_strip_fences(herkansing_ruw))
        except UnsafeQueryError:
            return ChatAnswer(
                text="Ik kon deze vraag niet vertalen naar een passende databasequery. "
                "Probeer de vraag concreter te stellen, bijvoorbeeld met een periode, "
                "een tabel- of een kolomnaam.",
            )

    # 5. Uitvoeren via de Repository, met een read-only databasepad. Een query die
    # de veiligheidscontrole doorstond maar toch niet uitvoerbaar is (bv. een door
    # het taalmodel verzonnen kolom of een syntaxfout) mag nooit als 500 naar de
    # aanroeper lekken; de gebruiker krijgt dan gewoon een duidelijk antwoord.
    try:
        column_names, rows = chat_repository.execute_safe_select(safe_sql)
    except SQLAlchemyError:
        return ChatAnswer(
            text="Ik kon deze vraag niet beantwoorden door een technisch probleem bij het "
            "uitvoeren van de query. Probeer het opnieuw of stel de vraag anders.",
        )

    # 6. Resultaat laten omzetten naar tekst, eventueel tabel/grafiekdata.
    final_answer_raw = provider.ask(
        system=system_prompt,
        user_message=_answer_prompt(question, column_names, rows, history),
    )
    return _parse_final_answer(final_answer_raw, column_names, rows, safe_sql)


def process_chat_question(
    question: str,
    session_id: str,
    customer_id: int | None = None,
    provider: AIProvider | None = None,
) -> ChatAnswer:
    """Beantwoordt de vraag en legt de sessie vast als Interaction.

    Een vervolgvraag met dezelfde `session_id` wordt aan de bestaande
    Interaction toegevoegd (geen nieuwe interaction); de eerste vraag van
    een sessie maakt er één aan, met `customer_id` indien gegeven. De berichten
    die al in die Interaction stonden, gaan als `history` mee de
    pijplijn in, zodat vervolgvragen in context worden beantwoord.
    """
    provider = provider or AnthropicProvider()

    with SessionLocal() as session:
        interaction = chat_repository.get_interaction_by_session(session, session_id)
        if interaction is None:
            interaction = chat_repository.create_interaction(session, session_id, customer_id)
        previous_messages = [(b.sender.value, b.text) for b in interaction.messages]
        session.commit()

    answer = answer_question(question, customer_id=customer_id, history=previous_messages, provider=provider)

    with SessionLocal() as session:
        interaction = chat_repository.get_interaction_by_session(session, session_id)

        chat_repository.add_message(session, interaction, Sender.user, question)
        chat_repository.add_message(session, interaction, Sender.agent, answer.text)

        instruction = chat_repository.get_active_agent_instruction(session)
        system_prompt = instruction.instruction if instruction else AGENT_INSTRUCTION_FALLBACK
        all_messages = [(b.sender.value, b.text) for b in interaction.messages]
        summary = provider.ask(
            system=system_prompt,
            user_message=_summary_prompt(all_messages),
        ).strip()
        chat_repository.update_summary(session, interaction, summary)

        session.commit()
        answer.interaction_id = interaction.id

    return answer


def _strip_fences(tekst: str) -> str:
    return _FENCE_PATTERN.sub("", tekst.strip()).strip()


def _format_history(history: list[tuple[str, str]]) -> str:
    if not history:
        return ""
    gesprek = "\n".join(f"{sender}: {tekst}" for sender, tekst in history)
    return f"Eerdere berichten in dit gesprek:\n{gesprek}\n\n"


def _table_selection_prompt(question: str, all_tables, history: list[tuple[str, str]] | None = None) -> str:
    tabellen_tekst = metadata_lookup.format_tables(all_tables)
    return (
        _format_history(history or [])
        + f"Beschikbare tabellen:\n{tabellen_tekst}\n\n"
        + f"Vraag van de gebruiker: {question}\n\n"
        "Welke tabellen zijn relevant om deze vraag te beantwoorden? Houd "
        "rekening met eerdere berichten in dit gesprek als de vraag daarnaar "
        'verwijst. Antwoord UITSLUITEND met geldige JSON: {"tabellen": '
        '["tabelnaam", ...]}, zonder markdown-fences, en gebruik alleen namen '
        "uit de lijst hierboven."
    )


def _sql_generation_prompt(
    question: str,
    columns,
    example_questions,
    customer_id: int | None = None,
    history: list[tuple[str, str]] | None = None,
) -> str:
    kolommen_tekst = metadata_lookup.format_columns(columns)
    voorbeelden_tekst = metadata_lookup.format_example_questions(example_questions)
    scope_instructie = ""
    if customer_id is not None:
        scope_instructie = (
            f"\n\nDeze vraag gaat uitsluitend over de klant met customer_id = {customer_id}. "
            "Beperk de query tot deze klant: filter rechtstreeks op customer_id als de "
            "tabel die kolom heeft, of join naar de tabel die dat wel heeft als dat "
            "niet zo is. Geef nooit gegevens van andere klanten terug."
        )
    return (
        _format_history(history or [])
        + f"Kolommen van de relevante tabellen:\n{kolommen_tekst}\n\n"
        + f"Voorbeeldvragen met bijbehorende SQL:\n{voorbeelden_tekst}\n\n"
        + f"Vraag van de gebruiker: {question}{scope_instructie}\n\n"
        "Schrijf een enkele MySQL SELECT-query die deze vraag beantwoordt. Houd "
        "rekening met eerdere berichten in dit gesprek als de vraag daarnaar "
        "verwijst (bijvoorbeeld met 'en vorige maand?' of 'en zijn adres?'). "
        "Antwoord UITSLUITEND met de SQL-query, zonder uitleg en zonder "
        "markdown-fences."
    )


def _sql_retry_prompt(
    question: str,
    columns,
    example_questions,
    customer_id: int | None,
    history: list[tuple[str, str]] | None,
    vorige_sql: str,
    afkeuringsreden: str,
) -> str:
    return (
        _sql_generation_prompt(question, columns, example_questions, customer_id, history)
        + f"\n\nJe vorige antwoord was geen geldige query en is afgekeurd:\n{vorige_sql}\n\n"
        + f"Reden van afkeuring: {afkeuringsreden}\n\n"
        "Schrijf een nieuwe, geldige enkele MySQL SELECT-query die de vraag alsnog "
        "beantwoordt. Antwoord opnieuw UITSLUITEND met de SQL-query, zonder uitleg en "
        "zonder markdown-fences."
    )


def _answer_prompt(
    question: str,
    column_names: list[str],
    rows: list[tuple],
    history: list[tuple[str, str]] | None = None,
) -> str:
    rijen_als_dicts = [dict(zip(column_names, rij)) for rij in rows]
    data_json = json.dumps(rijen_als_dicts, default=str, ensure_ascii=False)
    return (
        _format_history(history or [])
        + f"Vraag van de gebruiker: {question}\n\n"
        + f"Queryresultaat (kolommen: {column_names}):\n{data_json}\n\n"
        "Antwoord UITSLUITEND met geldige JSON, zonder markdown-fences, in dit "
        'formaat: {"tekst": "<antwoord in lopende tekst>", "tabel": true of '
        'false (toon het resultaat als tabel), "grafiek": null of '
        '{"labels": [...], "waarden": [...], "eenheid": "<eenheid>"} (alleen '
        "vullen bij een vraag over een reeks/trend in de tijd)."
    )


def _summary_prompt(messages: list[tuple[str, str]]) -> str:
    gesprek = "\n".join(f"{sender}: {tekst}" for sender, tekst in messages)
    return (
        f"Gesprek tot nu toe in dit klantcontact:\n{gesprek}\n\n"
        "Vat dit klantcontact samen in maximaal twee zinnen, voor intern gebruik "
        "door een medewerker. Antwoord UITSLUITEND met de samenvattingstekst, "
        "zonder aanhef, zonder markdown-fences."
    )


def _parse_final_answer(
    answer: str, column_names: list[str], rows: list[tuple], sql: str
) -> ChatAnswer:
    try:
        data = json.loads(_strip_fences(answer))
    except json.JSONDecodeError:
        return ChatAnswer(text=answer.strip(), sql=sql)

    tekst = data.get("tekst") or answer.strip()

    tabel = None
    if data.get("tabel"):
        ruwe_tabel = [dict(zip(column_names, rij)) for rij in rows]
        tabel = json.loads(json.dumps(ruwe_tabel, default=str, ensure_ascii=False))

    grafiek = data.get("grafiek") or None

    return ChatAnswer(text=tekst, table=tabel, chart=grafiek, sql=sql)
