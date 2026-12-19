"""AI-provider-wrapper (ENER-7, Core/Components).

Abstraheert de aanroep naar een taalmodel achter één simpele interface
(`vraag(systeem, gebruikersbericht) -> str`), zodat:
- services niets van de Anthropic-SDK hoeven te weten;
- tests een deterministische fake-implementatie kunnen injecteren zonder een
  echte ANTHROPIC_API_KEY (zie backend/tests/core/services/test_chat_agent_service.py).

De Anthropic-client wordt lazy aangemaakt: enkel instantiëren van
AnthropicProvider (het standaard pad in chat_agent_service) mag nooit falen
als de key ontbreekt — pas de eerste echte aanroep faalt dan, met een
duidelijke foutmelding.
"""
import os

DEFAULT_MODEL = "claude-sonnet-5-5"


class AIProvider:
    """Interface voor een taalmodel-aanroep met systeemprompt + gebruikersbericht."""

    def vraag(self, systeem: str, gebruikersbericht: str) -> str:
        raise NotImplementedError


class AnthropicProvider(AIProvider):
    """Wrapper rond de Anthropic Claude API. Leest de key uit ANTHROPIC_API_KEY."""

    def __init__(self, model: str | None = None):
        self._model = model or os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL)
        self._client = None

    def _client_of_maak_aan(self):
        if self._client is None:
            import anthropic

            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise RuntimeError(
                    "ANTHROPIC_API_KEY ontbreekt. Zet de omgevingsvariabele om de "
                    "chat-agent daadwerkelijk te kunnen gebruiken."
                )
            self._client = anthropic.Anthropic(api_key=api_key)
        return self._client

    def vraag(self, systeem: str, gebruikersbericht: str) -> str:
        client = self._client_of_maak_aan()
        antwoord = client.messages.create(
            model=self._model,
            max_tokens=1024,
            system=systeem,
            messages=[{"role": "user", "content": gebruikersbericht}],
        )
        return "".join(blok.text for blok in antwoord.content if blok.type == "text")
