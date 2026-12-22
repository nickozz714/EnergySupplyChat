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

    def ask(self, system: str, user_message: str) -> str:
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
            json.dumps({"tabellen": ["customer"]}),
            "SELECT COUNT(*) AS aantal FROM customer",
            json.dumps({"tekst": "Er zijn klanten.", "tabel": False, "grafiek": None}),
            "Samenvatting via de API.",
        ],
    )

    client = TestClient(app)
    response = client.post(
        "/chat", json={"question": "Hoeveel klanten zijn er?", "session_id": sessie_id}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["text"] == "Er zijn klanten."
    assert data["interaction_id"] is not None

    with SessionLocal() as session:
        interaction = chat_agent_service.chat_repository.get_interaction_by_session(session, sessie_id)
        assert interaction is not None
        assert len(interaction.messages) == 2


def test_post_chat_met_klant_id_zet_klant_id_op_contactmoment(monkeypatch):
    sessie_id = f"test-sessie-router-2-{uuid.uuid4()}"
    _patch_anthropic_provider(
        monkeypatch,
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT name FROM customer WHERE id = 3 LIMIT 1",
            json.dumps({"tekst": "Dit zijn uw gegevens.", "tabel": False, "grafiek": None}),
            "Samenvatting voor klant 3.",
        ],
    )

    client = TestClient(app)
    response = client.post(
        "/chat",
        json={"question": "Wat zijn mijn gegevens?", "session_id": sessie_id, "customer_id": 3},
    )

    assert response.status_code == 200

    with SessionLocal() as session:
        interaction = chat_agent_service.chat_repository.get_interaction_by_session(session, sessie_id)
        assert interaction.customer_id == 3
