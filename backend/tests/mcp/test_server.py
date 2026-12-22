import json

import pytest

from app.core.components.ai_provider import AIProvider
from app.core.services import chat_agent_service, settings_service, customer_service
from app.mcp import server


class _GescripteProvider(AIProvider):
    def __init__(self, antwoorden: list[str]):
        self._antwoorden = list(antwoorden)

    def ask(self, system: str, user_message: str) -> str:
        return self._antwoorden.pop(0)


def _patch_anthropic_provider(monkeypatch, antwoorden: list[str]):
    monkeypatch.setattr(
        chat_agent_service, "AnthropicProvider", lambda *a, **k: _GescripteProvider(antwoorden)
    )


def test_zoek_klanten_komt_overeen_met_klant_service():
    via_mcp = server.search_customers()
    via_service = customer_service.list_customers()
    assert [k.id for k in via_mcp] == [k.id for k in via_service]


def test_zoek_klanten_filtert_op_naam():
    alle = server.search_customers()
    eerste_naam = alle[0].name
    gefilterd = server.search_customers(name=eerste_naam[:5])
    assert alle[0].id in [k.id for k in gefilterd]
    assert len(gefilterd) <= len(alle)


def test_klant_detail_komt_overeen_met_klant_service():
    customer_id = server.search_customers()[0].id
    via_mcp = server.customer_detail(customer_id)
    via_service = customer_service.get_customer_overview(customer_id)
    assert via_mcp.model_dump() == via_service.model_dump()


def test_klant_detail_onbekend_id_geeft_none():
    assert server.customer_detail(-1) is None


def test_stel_vraag_beantwoordt_en_legt_contactmoment_vast(monkeypatch):
    customer_id = server.search_customers()[0].id
    naam = server.customer_detail(customer_id).name
    _patch_anthropic_provider(
        monkeypatch,
        [
            json.dumps({"tabellen": ["customer"]}),
            "SELECT name FROM customer WHERE id = {} LIMIT 1".format(customer_id),
            json.dumps(
                {"tekst": f"Dit is klant {naam}.", "tabel": False, "grafiek": None}
            ),
            "Vraag over de klantnaam via MCP.",
        ],
    )

    aantal_voor = len(server.customer_detail(customer_id).interactions)

    antwoord = server.ask_question("Wat is de naam van deze klant?", customer_id=customer_id)

    assert antwoord.interaction_id is not None
    assert naam in antwoord.text

    detail_na = server.customer_detail(customer_id)
    assert len(detail_na.interactions) == aantal_voor + 1


def test_agent_instructie_via_mcp_komt_overeen_met_service():
    via_mcp = server.get_agent_instruction()
    via_service = settings_service.get_agent_instruction()
    assert via_mcp.model_dump() == via_service.model_dump()


def test_wijzig_agent_instructie_via_mcp_werkt_meteen_door(monkeypatch):
    oorspronkelijk = server.get_agent_instruction()
    try:
        bijgewerkt = server.update_agent_instruction("MCP-testinstructie ENER-11.")
        assert bijgewerkt.instruction == "MCP-testinstructie ENER-11."
        assert settings_service.get_agent_instruction().instruction == "MCP-testinstructie ENER-11."
    finally:
        settings_service.update_agent_instruction(oorspronkelijk.instruction)


def test_lege_agent_instructie_via_mcp_wordt_geweigerd():
    with pytest.raises(settings_service.EmptyInstructionError):
        server.update_agent_instruction("")


def test_voorbeeldvraag_toevoegen_en_verwijderen_via_mcp():
    aantal_voor = len(server.get_example_questions())
    nieuwe = server.add_example_question("MCP-testvraag?", "SELECT 1")
    assert len(server.get_example_questions()) == aantal_voor + 1

    assert server.delete_example_question(nieuwe.id) is True
    assert len(server.get_example_questions()) == aantal_voor
