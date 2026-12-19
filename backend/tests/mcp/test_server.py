import json

import pytest

from app.core.components.ai_provider import AIProvider
from app.core.services import chat_agent_service, instellingen_service, klant_service
from app.mcp import server


class _GescripteProvider(AIProvider):
    def __init__(self, antwoorden: list[str]):
        self._antwoorden = list(antwoorden)

    def vraag(self, systeem: str, gebruikersbericht: str) -> str:
        return self._antwoorden.pop(0)


def _patch_anthropic_provider(monkeypatch, antwoorden: list[str]):
    monkeypatch.setattr(
        chat_agent_service, "AnthropicProvider", lambda *a, **k: _GescripteProvider(antwoorden)
    )


def test_zoek_klanten_komt_overeen_met_klant_service():
    via_mcp = server.zoek_klanten()
    via_service = klant_service.list_klanten()
    assert [k.id for k in via_mcp] == [k.id for k in via_service]


def test_zoek_klanten_filtert_op_naam():
    alle = server.zoek_klanten()
    eerste_naam = alle[0].naam
    gefilterd = server.zoek_klanten(naam=eerste_naam[:5])
    assert alle[0].id in [k.id for k in gefilterd]
    assert len(gefilterd) <= len(alle)


def test_klant_detail_komt_overeen_met_klant_service():
    klant_id = server.zoek_klanten()[0].id
    via_mcp = server.klant_detail(klant_id)
    via_service = klant_service.get_klant_overzicht(klant_id)
    assert via_mcp.model_dump() == via_service.model_dump()


def test_klant_detail_onbekend_id_geeft_none():
    assert server.klant_detail(-1) is None


def test_stel_vraag_beantwoordt_en_legt_contactmoment_vast(monkeypatch):
    klant_id = server.zoek_klanten()[0].id
    naam = server.klant_detail(klant_id).naam
    _patch_anthropic_provider(
        monkeypatch,
        [
            json.dumps({"tabellen": ["klant"]}),
            "SELECT naam FROM klant WHERE id = {} LIMIT 1".format(klant_id),
            json.dumps(
                {"tekst": f"Dit is klant {naam}.", "tabel": False, "grafiek": None}
            ),
            "Vraag over de klantnaam via MCP.",
        ],
    )

    aantal_voor = len(server.klant_detail(klant_id).contactmomenten)

    antwoord = server.stel_vraag("Wat is de naam van deze klant?", klant_id=klant_id)

    assert antwoord.contactmoment_id is not None
    assert naam in antwoord.tekst

    detail_na = server.klant_detail(klant_id)
    assert len(detail_na.contactmomenten) == aantal_voor + 1


def test_agent_instructie_via_mcp_komt_overeen_met_service():
    via_mcp = server.haal_agent_instructie()
    via_service = instellingen_service.haal_agent_instructie()
    assert via_mcp.model_dump() == via_service.model_dump()


def test_wijzig_agent_instructie_via_mcp_werkt_meteen_door(monkeypatch):
    oorspronkelijk = server.haal_agent_instructie()
    try:
        bijgewerkt = server.wijzig_agent_instructie("MCP-testinstructie ENER-11.")
        assert bijgewerkt.instructie == "MCP-testinstructie ENER-11."
        assert instellingen_service.haal_agent_instructie().instructie == "MCP-testinstructie ENER-11."
    finally:
        instellingen_service.wijzig_agent_instructie(oorspronkelijk.instructie)


def test_lege_agent_instructie_via_mcp_wordt_geweigerd():
    with pytest.raises(instellingen_service.LegeInstructieError):
        server.wijzig_agent_instructie("")


def test_voorbeeldvraag_toevoegen_en_verwijderen_via_mcp():
    aantal_voor = len(server.haal_voorbeeldvragen())
    nieuwe = server.voeg_voorbeeldvraag_toe("MCP-testvraag?", "SELECT 1")
    assert len(server.haal_voorbeeldvragen()) == aantal_voor + 1

    assert server.verwijder_voorbeeldvraag(nieuwe.id) is True
    assert len(server.haal_voorbeeldvragen()) == aantal_voor
