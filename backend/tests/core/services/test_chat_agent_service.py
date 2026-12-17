import json
import uuid

from app.core.components.ai_provider import AIProvider
from app.core.db import SessionLocal
from app.core.models import Klant
from app.core.schemas.chat import ChatAntwoord
from app.core.services import chat_agent_service


class FakeAIProvider(AIProvider):
    """Scripted fake voor tests: geeft steeds het volgende antwoord uit de
    wachtrij terug en onthoudt elke (systeem, gebruikersbericht)-aanroep,
    zodat tests kunnen verifiëren wat er daadwerkelijk naar het 'model' ging."""

    def __init__(self, antwoorden: list[str]):
        self._antwoorden = list(antwoorden)
        self.aanroepen: list[tuple[str, str]] = []

    def vraag(self, systeem: str, gebruikersbericht: str) -> str:
        self.aanroepen.append((systeem, gebruikersbericht))
        return self._antwoorden.pop(0)


def _actieve_instructie_tekst() -> str:
    with SessionLocal() as session:
        instructie = chat_agent_service.chat_repository.haal_actieve_agent_instructie(session)
        return instructie.instructie if instructie else chat_agent_service.AGENT_INSTRUCTIE_FALLBACK


def _eerste_klant_naam() -> str:
    with SessionLocal() as session:
        klant = session.query(Klant).order_by(Klant.id).first()
        return klant.naam


def test_vraag_over_specifieke_klant_komt_overeen_met_mockdata():
    naam = _eerste_klant_naam()
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT naam, adres FROM klant ORDER BY id LIMIT 1",
            json.dumps({"tekst": f"De eerste klant is {naam}.", "tabel": False, "grafiek": None}),
        ]
    )

    antwoord = chat_agent_service.beantwoord_vraag("Wie is de eerste klant?", provider=fake)

    assert isinstance(antwoord, ChatAntwoord)
    assert naam in antwoord.tekst
    assert antwoord.sql is not None and "LIMIT" in antwoord.sql


def test_vraag_over_verbruikstrend_geeft_ook_grafiekdata():
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["meting"]}),
            "SELECT granulariteit, SUM(waarde) AS totaal FROM meting "
            "WHERE granulariteit = 'maand' GROUP BY granulariteit LIMIT 10",
            json.dumps(
                {
                    "tekst": "Het verbruik toont een stijgende trend over de laatste maanden.",
                    "tabel": False,
                    "grafiek": {"labels": ["jan", "feb"], "waarden": [100, 120], "eenheid": "kWh"},
                }
            ),
        ]
    )

    antwoord = chat_agent_service.beantwoord_vraag(
        "Wat is de verbruikstrend over de laatste maanden?", provider=fake
    )

    assert antwoord.grafiek is not None
    assert antwoord.grafiek["eenheid"] == "kWh"
    assert antwoord.tekst


def test_onveilige_query_wordt_geweigerd_en_niet_uitgevoerd(monkeypatch):
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "DELETE FROM klant",
        ]
    )

    def _mag_niet_aangeroepen_worden(sql):
        raise AssertionError("voer_veilige_select_uit mag niet aangeroepen worden voor een onveilige query")

    monkeypatch.setattr(
        chat_agent_service.chat_repository, "voer_veilige_select_uit", _mag_niet_aangeroepen_worden
    )

    antwoord = chat_agent_service.beantwoord_vraag("Verwijder alle klanten", provider=fake)

    assert "niet veilig" in antwoord.tekst.lower()
    assert antwoord.sql is None
    assert len(fake.aanroepen) == 2  # alleen tabelkeuze + sql-generatie, geen eindantwoord-call


def test_agent_instructie_stuurt_de_systeemprompt_van_elke_aanroep():
    actieve_tekst = _actieve_instructie_tekst()
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT COUNT(*) AS aantal FROM klant",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
        ]
    )

    chat_agent_service.beantwoord_vraag("Hoeveel klanten zijn er?", provider=fake)

    assert len(fake.aanroepen) == 3
    assert all(systeem == actieve_tekst for systeem, _ in fake.aanroepen)


def test_beantwoord_vraag_is_aanroepbaar_zonder_fastapi_of_mcp():
    """Plain function call, zoals vanuit een los testscript - geen Request-
    of MCP-tool-object nodig."""
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT COUNT(*) AS aantal FROM klant",
            json.dumps({"tekst": "Klaar.", "tabel": False, "grafiek": None}),
        ]
    )
    resultaat = chat_agent_service.beantwoord_vraag("Simpele vraag", provider=fake)
    assert isinstance(resultaat, ChatAntwoord)


def test_verwerk_chatvraag_scoped_tot_klant_stuurt_klant_id_mee_in_sql_prompt():
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT naam FROM klant WHERE id = 7 LIMIT 1",
            json.dumps({"tekst": "Dit is uw gegeven.", "tabel": False, "grafiek": None}),
            "Klant vroeg naar eigen gegevens.",
        ]
    )

    chat_agent_service.verwerk_chatvraag(
        "Wat zijn mijn gegevens?", sessie_id=f"test-sessie-scope-1-{uuid.uuid4()}", klant_id=7, provider=fake
    )

    _, sql_prompt = fake.aanroepen[1]
    assert "klant_id = 7" in sql_prompt
    assert "Beperk de query tot deze klant" in sql_prompt


def test_verwerk_chatvraag_zonder_klant_id_bevat_geen_scope_instructie():
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT COUNT(*) AS aantal FROM klant",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Vraag over het hele klantenbestand.",
        ]
    )

    chat_agent_service.verwerk_chatvraag(
        "Hoeveel klanten zijn er?", sessie_id=f"test-sessie-geen-scope-1-{uuid.uuid4()}", klant_id=None, provider=fake
    )

    _, sql_prompt = fake.aanroepen[1]
    assert "Beperk de query tot deze klant" not in sql_prompt
    assert "uitsluitend over de klant met klant_id" not in sql_prompt


def test_verwerk_chatvraag_legt_contactmoment_en_berichten_vast():
    sessie_id = f"test-sessie-contactmoment-1-{uuid.uuid4()}"
    fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT COUNT(*) AS aantal FROM klant",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Korte samenvatting van dit contact.",
        ]
    )

    antwoord = chat_agent_service.verwerk_chatvraag(
        "Hoeveel klanten zijn er?", sessie_id=sessie_id, provider=fake
    )

    assert antwoord.contactmoment_id is not None

    with SessionLocal() as session:
        contactmoment = chat_agent_service.chat_repository.haal_contactmoment_bij_sessie(session, sessie_id)
        assert contactmoment is not None
        assert contactmoment.samenvatting == "Korte samenvatting van dit contact."
        teksten = [(b.afzender.value, b.tekst) for b in contactmoment.berichten]
        assert ("gebruiker", "Hoeveel klanten zijn er?") in teksten
        assert ("agent", "Er zijn klanten.") in teksten


def test_vervolgvraag_met_zelfde_sessie_id_komt_bij_hetzelfde_contactmoment():
    sessie_id = f"test-sessie-vervolg-1-{uuid.uuid4()}"

    eerste_fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT COUNT(*) AS aantal FROM klant",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Eerste samenvatting.",
        ]
    )
    eerste_antwoord = chat_agent_service.verwerk_chatvraag(
        "Hoeveel klanten zijn er?", sessie_id=sessie_id, provider=eerste_fake
    )

    tweede_fake = FakeAIProvider(
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT naam FROM klant ORDER BY id LIMIT 1",
            json.dumps({"tekst": "De eerste klant.", "tabel": False, "grafiek": None}),
            "Bijgewerkte samenvatting.",
        ]
    )
    tweede_antwoord = chat_agent_service.verwerk_chatvraag(
        "En wie is de eerste klant?", sessie_id=sessie_id, provider=tweede_fake
    )

    assert tweede_antwoord.contactmoment_id == eerste_antwoord.contactmoment_id

    with SessionLocal() as session:
        contactmoment = chat_agent_service.chat_repository.haal_contactmoment_bij_sessie(session, sessie_id)
        assert contactmoment is not None
        assert len(contactmoment.berichten) == 4
        assert contactmoment.samenvatting == "Bijgewerkte samenvatting."
