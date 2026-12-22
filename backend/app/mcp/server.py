# Dunne MCP-laag: roept uitsluitend Core-services aan, nooit de API.
import uuid

from mcp.server.mcpserver import MCPServer

from app.core.schemas.chat import ChatAnswer
from app.core.schemas.settings import AgentInstructionSchema, ExampleQuestionSchema
from app.core.schemas.customer import CustomerOverview, CustomerSummary
from app.core.services import chat_agent_service, settings_service, customer_service

mcp_server = MCPServer("EnergySupplyChat")


@mcp_server.tool()
def search_customers(name: str | None = None) -> list[CustomerSummary]:
    """Zoek klanten, optioneel gefilterd op (een deel van) de naam."""
    return customer_service.list_customers(name=name)


@mcp_server.tool()
def customer_detail(customer_id: int) -> CustomerOverview | None:
    """Haal het volledige klantoverzicht op (accounts, contracten, aansluitingen,
    facturen en contactmomenten) voor één klant."""
    return customer_service.get_customer_overview(customer_id)


@mcp_server.tool()
def ask_question(question: str, customer_id: int | None = None) -> ChatAnswer:
    """Stel een vraag aan de chat-agent. Wordt, net als via de API, vastgelegd
    als Interaction voor de (nieuw aangemaakte) sessie van deze aanroep."""
    return chat_agent_service.process_chat_question(
        question=question,
        session_id=str(uuid.uuid4()),
        customer_id=customer_id,
    )


@mcp_server.tool()
def get_agent_instruction() -> AgentInstructionSchema | None:
    """Haal de huidige actieve AgentInstruction op (systeeminstructie van de chat-agent)."""
    return settings_service.get_agent_instruction()


@mcp_server.tool()
def update_agent_instruction(instruction: str) -> AgentInstructionSchema:
    """Wijzig de actieve AgentInstruction. Wordt direct gebruikt bij de
    eerstvolgende chatvraag (via API én via MCP), zonder herstart. Een lege
    instructie wordt geweigerd."""
    return settings_service.update_agent_instruction(instruction)


@mcp_server.tool()
def get_example_questions() -> list[ExampleQuestionSchema]:
    """Haal alle ExampleQuestion-rijen op (few-shot voorbeelden voor de chat-agent)."""
    return settings_service.get_example_questions()


@mcp_server.tool()
def add_example_question(question: str, example_sql: str) -> ExampleQuestionSchema:
    """Voeg een nieuwe ExampleQuestion (vraag + bijbehorende voorbeeld-SQL) toe."""
    return settings_service.add_example_question(question, example_sql)


@mcp_server.tool()
def delete_example_question(example_question_id: int) -> bool:
    """Verwijder een ExampleQuestion op id. Geeft False terug als die niet bestond."""
    return settings_service.delete_example_question(example_question_id)


if __name__ == "__main__":
    mcp_server.run(transport="streamable-http", host="0.0.0.0", port=8001)
