import json
import uuid

from app.core.components.ai_provider import AIProvider
from app.core.db import SessionLocal
from app.core.models import Customer
from app.core.schemas.chat import ChatAnswer
from app.core.services import chat_agent_service


class FakeAIProvider(AIProvider):
    """Scripted fake voor tests: geeft steeds het volgende antwoord uit de
    wachtrij terug en onthoudt elke (system, user_message)-aanroep,
    zodat tests kunnen verifiëren wat er daadwerkelijk naar het 'model' ging."""

    def __init__(self, antwoorden: list[str]):
        self._antwoorden = list(antwoorden)
        self.aanroepen: list[tuple[str, str]] = []

    def ask(self, system: str, user_message: str) -> str:
        self.aanroepen.append((system, user_message))
        return self._antwoorden.pop(0)


def _actieve_instructie_tekst() -> str:
    with SessionLocal() as session:
        instructie = chat_agent_service.chat_repository.get_active_agent_instruction(session)
        return instructie.instruction if instructie else chat_agent_service.AGENT_INSTRUCTION_FALLBACK


def _eerste_klant_naam() -> str:
    with SessionLocal() as session:
        customer = session.query(Customer).order_by(Customer.id).first()
        return customer.name


def test_vraag_over_specifieke_klant_komt_overeen_met_mockdata():
    naam = _eerste_klant_naam()
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT name, address FROM customer ORDER BY id LIMIT 1",
            json.dumps({"tekst": f"De eerste klant is {naam}.", "tabel": False, "grafiek": None}),
        ]
    )

    antwoord = chat_agent_service.answer_question("Wie is de eerste klant?", provider=fake)

    assert isinstance(antwoord, ChatAnswer)
    assert naam in antwoord.text
    assert antwoord.sql is not None and "LIMIT" in antwoord.sql


def test_vraag_over_verbruikstrend_geeft_ook_grafiekdata():
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["reading"]}),
            "SELECT granularity, SUM(value) AS totaal FROM reading "
            "WHERE granularity = 'month' GROUP BY granularity LIMIT 10",
            json.dumps(
                {
                    "tekst": "Het verbruik toont een stijgende trend over de laatste maanden.",
                    "tabel": False,
                    "grafiek": {"labels": ["jan", "feb"], "waarden": [100, 120], "eenheid": "kWh"},
                }
            ),
        ]
    )

    antwoord = chat_agent_service.answer_question(
        "Wat is de verbruikstrend over de laatste maanden?", provider=fake
    )

    assert antwoord.chart is not None
    assert antwoord.chart["eenheid"] == "kWh"
    assert antwoord.text


def test_onveilige_query_wordt_geweigerd_en_niet_uitgevoerd(monkeypatch):
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "DELETE FROM customer",
            "DELETE FROM customer",
        ]
    )

    def _mag_niet_aangeroepen_worden(sql):
        raise AssertionError("execute_safe_select mag niet aangeroepen worden voor een onveilige query")

    monkeypatch.setattr(
        chat_agent_service.chat_repository, "execute_safe_select", _mag_niet_aangeroepen_worden
    )

    antwoord = chat_agent_service.answer_question("Verwijder alle klanten", provider=fake)

    assert antwoord.sql is None
    assert len(fake.aanroepen) == 3  # tabelkeuze + sql-generatie + herkansing, geen eindantwoord-call


def test_agent_instructie_stuurt_de_systeemprompt_van_elke_aanroep():
    actieve_tekst = _actieve_instructie_tekst()
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT COUNT(*) AS aantal FROM customer",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
        ]
    )

    chat_agent_service.answer_question("Hoeveel klanten zijn er?", provider=fake)

    assert len(fake.aanroepen) == 3
    assert all(systeem == actieve_tekst for systeem, _ in fake.aanroepen)


def test_beantwoord_vraag_is_aanroepbaar_zonder_fastapi_of_mcp():
    """Plain function call, zoals vanuit een los testscript - geen Request-
    of MCP-tool-object nodig."""
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT COUNT(*) AS aantal FROM customer",
            json.dumps({"tekst": "Klaar.", "tabel": False, "grafiek": None}),
        ]
    )
    resultaat = chat_agent_service.answer_question("Simpele vraag", provider=fake)
    assert isinstance(resultaat, ChatAnswer)


def test_verwerk_chatvraag_scoped_tot_klant_stuurt_klant_id_mee_in_sql_prompt():
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT name FROM customer WHERE id = 7 LIMIT 1",
            json.dumps({"tekst": "Dit is uw gegeven.", "tabel": False, "grafiek": None}),
            "Klant vroeg naar eigen gegevens.",
        ]
    )

    chat_agent_service.process_chat_question(
        "Wat zijn mijn gegevens?", session_id=f"test-sessie-scope-1-{uuid.uuid4()}", customer_id=7, provider=fake
    )

    _, sql_prompt = fake.aanroepen[1]
    assert "customer_id = 7" in sql_prompt
    assert "Beperk de query tot deze klant" in sql_prompt


def test_verwerk_chatvraag_zonder_klant_id_bevat_geen_scope_instructie():
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT COUNT(*) AS aantal FROM customer",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Vraag over het hele klantenbestand.",
        ]
    )

    chat_agent_service.process_chat_question(
        "Hoeveel klanten zijn er?", session_id=f"test-sessie-geen-scope-1-{uuid.uuid4()}", customer_id=None, provider=fake
    )

    _, sql_prompt = fake.aanroepen[1]
    assert "Beperk de query tot deze klant" not in sql_prompt
    assert "uitsluitend over de klant met customer_id" not in sql_prompt


def test_verwerk_chatvraag_legt_contactmoment_en_berichten_vast():
    sessie_id = f"test-sessie-contactmoment-1-{uuid.uuid4()}"
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT COUNT(*) AS aantal FROM customer",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Korte samenvatting van dit contact.",
        ]
    )

    antwoord = chat_agent_service.process_chat_question(
        "Hoeveel klanten zijn er?", session_id=sessie_id, provider=fake
    )

    assert antwoord.interaction_id is not None

    with SessionLocal() as session:
        interaction = chat_agent_service.chat_repository.get_interaction_by_session(session, sessie_id)
        assert interaction is not None
        assert interaction.summary == "Korte samenvatting van dit contact."
        teksten = [(b.sender.value, b.text) for b in interaction.messages]
        assert ("user", "Hoeveel klanten zijn er?") in teksten
        assert ("agent", "Er zijn klanten.") in teksten


def test_vervolgvraag_met_zelfde_sessie_id_komt_bij_hetzelfde_contactmoment():
    sessie_id = f"test-sessie-vervolg-1-{uuid.uuid4()}"

    eerste_fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT COUNT(*) AS aantal FROM customer",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Eerste samenvatting.",
        ]
    )
    eerste_antwoord = chat_agent_service.process_chat_question(
        "Hoeveel klanten zijn er?", session_id=sessie_id, provider=eerste_fake
    )

    tweede_fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT name FROM customer ORDER BY id LIMIT 1",
            json.dumps({"tekst": "De eerste klant.", "tabel": False, "grafiek": None}),
            "Bijgewerkte samenvatting.",
        ]
    )
    tweede_antwoord = chat_agent_service.process_chat_question(
        "En wie is de eerste klant?", session_id=sessie_id, provider=tweede_fake
    )

    assert tweede_antwoord.interaction_id == eerste_antwoord.interaction_id

    with SessionLocal() as session:
        interaction = chat_agent_service.chat_repository.get_interaction_by_session(session, sessie_id)
        assert interaction is not None
        assert len(interaction.messages) == 4
        assert interaction.summary == "Bijgewerkte samenvatting."
