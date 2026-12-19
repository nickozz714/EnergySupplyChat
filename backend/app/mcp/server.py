# Dunne MCP-laag: roept uitsluitend Core-services aan, nooit de API.
import uuid

from mcp.server.mcpserver import MCPServer

from app.core.schemas.chat import ChatAntwoord
from app.core.schemas.instellingen import AgentInstructieSchema, VoorbeeldVraagSchema
from app.core.schemas.klant import KlantOverzicht, KlantSamenvatting
from app.core.services import chat_agent_service, instellingen_service, klant_service

mcp_server = MCPServer("EnergySupplyChat")


@mcp_server.tool()
def zoek_klanten(naam: str | None = None) -> list[KlantSamenvatting]:
    """Zoek klanten, optioneel gefilterd op (een deel van) de naam."""
    return klant_service.list_klanten(naam=naam)


@mcp_server.tool()
def klant_detail(klant_id: int) -> KlantOverzicht | None:
    """Haal het volledige klantoverzicht op (accounts, contracten, aansluitingen,
    facturen en contactmomenten) voor één klant."""
    return klant_service.get_klant_overzicht(klant_id)


@mcp_server.tool()
def stel_vraag(vraag: str, klant_id: int | None = None) -> ChatAntwoord:
    """Stel een vraag aan de chat-agent. Wordt, net als via de API, vastgelegd
    als Contactmoment voor de (nieuw aangemaakte) sessie van deze aanroep."""
    return chat_agent_service.verwerk_chatvraag(
        vraag=vraag,
        sessie_id=str(uuid.uuid4()),
        klant_id=klant_id,
    )


@mcp_server.tool()
def haal_agent_instructie() -> AgentInstructieSchema | None:
    """Haal de huidige actieve AgentInstructie op (systeeminstructie van de chat-agent)."""
    return instellingen_service.haal_agent_instructie()


@mcp_server.tool()
def wijzig_agent_instructie(instructie: str) -> AgentInstructieSchema:
    """Wijzig de actieve AgentInstructie. Wordt direct gebruikt bij de
    eerstvolgende chatvraag (via API én via MCP), zonder herstart. Een lege
    instructie wordt geweigerd."""
    return instellingen_service.wijzig_agent_instructie(instructie)


@mcp_server.tool()
def haal_voorbeeldvragen() -> list[VoorbeeldVraagSchema]:
    """Haal alle VoorbeeldVraag-rijen op (few-shot voorbeelden voor de chat-agent)."""
    return instellingen_service.haal_voorbeeldvragen()


@mcp_server.tool()
def voeg_voorbeeldvraag_toe(vraag: str, voorbeeld_sql: str) -> VoorbeeldVraagSchema:
    """Voeg een nieuwe VoorbeeldVraag (vraag + bijbehorende voorbeeld-SQL) toe."""
    return instellingen_service.voeg_voorbeeldvraag_toe(vraag, voorbeeld_sql)


@mcp_server.tool()
def verwijder_voorbeeldvraag(voorbeeldvraag_id: int) -> bool:
    """Verwijder een VoorbeeldVraag op id. Geeft False terug als die niet bestond."""
    return instellingen_service.verwijder_voorbeeldvraag(voorbeeldvraag_id)


if __name__ == "__main__":
    mcp_server.run(transport="streamable-http", host="0.0.0.0", port=8001)
