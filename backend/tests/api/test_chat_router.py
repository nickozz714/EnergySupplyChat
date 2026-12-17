import json
import uuid

from fastapi.testclient import TestClient

from app.api.main import app
from app.core.components.ai_provider import AIProvider
from app.core.db import SessionLocal
from app.core.services import chat_agent_service


class _GescripteProvider(AIProvider):
    def __init__(self, antwoorden: list[str]):
        self._antwoorden = list(antwoorden)

    def vraag(self, systeem: str, gebruikersbericht: str) -> str:
        return self._antwoorden.pop(0)


def _patch_anthropic_provider(monkeypatch, antwoorden: list[str]):
    monkeypatch.setattr(
        chat_agent_service, "AnthropicProvider", lambda *a, **k: _GescripteProvider(antwoorden)
    )


def test_post_chat_geeft_antwoord_en_legt_contactmoment_vast(monkeypatch):
    sessie_id = f"test-sessie-router-1-{uuid.uuid4()}"
    _patch_anthropic_provider(
        monkeypatch,
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT COUNT(*) AS aantal FROM klant",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Samenvatting via de API.",
        ],
    )

    client = TestClient(app)
    response = client.post(
        "/chat", json={"vraag": "Hoeveel klanten zijn er?", "sessie_id": sessie_id}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["tekst"] == "Er zijn klanten."
    assert data["contactmoment_id"] is not None

    with SessionLocal() as session:
        contactmoment = chat_agent_service.chat_repository.haal_contactmoment_bij_sessie(session, sessie_id)
        assert contactmoment is not None
        assert len(contactmoment.berichten) == 2


def test_post_chat_met_klant_id_zet_klant_id_op_contactmoment(monkeypatch):
    sessie_id = f"test-sessie-router-2-{uuid.uuid4()}"
    _patch_anthropic_provider(
        monkeypatch,
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT naam FROM klant WHERE id = 3 LIMIT 1",
            json.dumps({"tekst": "Dit zijn uw gegevens.", "tabel": False, "grafiek": None}),
            "Samenvatting voor klant 3.",
        ],
    )

    client = TestClient(app)
    response = client.post(
        "/chat",
        json={"vraag": "Wat zijn mijn gegevens?", "sessie_id": sessie_id, "klant_id": 3},
    )

    assert response.status_code == 200

    with SessionLocal() as session:
        contactmoment = chat_agent_service.chat_repository.haal_contactmoment_bij_sessie(session, sessie_id)
        assert contactmoment.klant_id == 3
