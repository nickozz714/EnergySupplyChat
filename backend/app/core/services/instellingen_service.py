"""Instellingen-service (Core/Services), zie ARCHITECTUUR.md.

Beheert de actieve AgentInstructie en de VoorbeeldVraag-rijen die de
chat-agent-pipeline (chat_agent_service) gebruikt, en geeft read-only inzage
in de TabelMetadata/KolomMetadata die diezelfde pipeline gebruikt om tabellen
te kiezen. Werkt rechtstreeks via de Repository, zodat zowel de API- als de
MCP-laag dezelfde functies kunnen aanroepen: een wijziging is meteen zichtbaar
voor de eerstvolgende aanroep van chat_agent_service, want die haalt de
actieve instructie en de voorbeeldvragen telkens opnieuw uit de database op
(geen caching).
"""
import json

from app.core.components.sql_veiligheid import OnveiligeQueryError, controleer_select_query
from app.core.db import SessionLocal
from app.core.repository import chat_repository, instellingen_repository
from app.core.schemas.instellingen import (
    AgentInstructieSchema,
    TabelMetadataSchema,
    VoorbeeldVraagSchema,
    VoorbeeldVraagTestResultaat,
)


class LegeInstructieError(ValueError):
    """Gegooid als een lege of alleen-witruimte AgentInstructie wordt opgeslagen."""


def haal_agent_instructie() -> AgentInstructieSchema | None:
    with SessionLocal() as session:
        instructie = instellingen_repository.haal_actieve_agent_instructie(session)
        return AgentInstructieSchema.model_validate(instructie) if instructie else None


def wijzig_agent_instructie(instructie: str) -> AgentInstructieSchema:
    tekst = instructie.strip() if instructie else ""
    if not tekst:
        raise LegeInstructieError("De agentinstructie mag niet leeg zijn.")

    with SessionLocal() as session:
        bijgewerkt = instellingen_repository.stel_agent_instructie_in(session, tekst)
        session.commit()
        session.refresh(bijgewerkt)
        return AgentInstructieSchema.model_validate(bijgewerkt)


def haal_voorbeeldvragen() -> list[VoorbeeldVraagSchema]:
    with SessionLocal() as session:
        vragen = instellingen_repository.haal_voorbeeldvragen(session)
        return [VoorbeeldVraagSchema.model_validate(vraag) for vraag in vragen]


def voeg_voorbeeldvraag_toe(vraag: str, voorbeeld_sql: str) -> VoorbeeldVraagSchema:
    with SessionLocal() as session:
        nieuwe = instellingen_repository.maak_voorbeeldvraag(session, vraag, voorbeeld_sql)
        session.commit()
        session.refresh(nieuwe)
        return VoorbeeldVraagSchema.model_validate(nieuwe)


def wijzig_voorbeeldvraag(
    voorbeeldvraag_id: int, vraag: str, voorbeeld_sql: str
) -> VoorbeeldVraagSchema | None:
    with SessionLocal() as session:
        bijgewerkt = instellingen_repository.wijzig_voorbeeldvraag(
            session, voorbeeldvraag_id, vraag, voorbeeld_sql
        )
        if bijgewerkt is None:
            return None
        session.commit()
        session.refresh(bijgewerkt)
        return VoorbeeldVraagSchema.model_validate(bijgewerkt)


def verwijder_voorbeeldvraag(voorbeeldvraag_id: int) -> bool:
    with SessionLocal() as session:
        verwijderd = instellingen_repository.verwijder_voorbeeldvraag(session, voorbeeldvraag_id)
        session.commit()
        return verwijderd


def test_voorbeeldvraag(voorbeeldvraag_id: int) -> VoorbeeldVraagTestResultaat | None:
    """Voert de opgeslagen SQL van een voorbeeldvraag uit via hetzelfde
    veiligheids- en read-only pad als de chat-agent, zodat een medewerker een
    voorbeeldvraag kan verifiëren zonder dat die ooit kan schrijven."""
    with SessionLocal() as session:
        voorbeeldvraag = instellingen_repository.haal_voorbeeldvraag(session, voorbeeldvraag_id)
        if voorbeeldvraag is None:
            return None
        sql = voorbeeldvraag.voorbeeld_sql

    veilige_sql = controleer_select_query(sql)
    kolomnamen, rijen = chat_repository.voer_veilige_select_uit(veilige_sql)
    rijen_als_dicts = [dict(zip(kolomnamen, rij)) for rij in rijen]
    return VoorbeeldVraagTestResultaat(
        kolommen=kolomnamen,
        rijen=json.loads(json.dumps(rijen_als_dicts, default=str, ensure_ascii=False)),
    )


def haal_datamodel() -> list[TabelMetadataSchema]:
    with SessionLocal() as session:
        tabellen = instellingen_repository.haal_alle_tabel_metadata(session)
        return [TabelMetadataSchema.model_validate(tabel) for tabel in tabellen]


__all__ = [
    "LegeInstructieError",
    "OnveiligeQueryError",
    "haal_agent_instructie",
    "wijzig_agent_instructie",
    "haal_voorbeeldvragen",
    "voeg_voorbeeldvraag_toe",
    "wijzig_voorbeeldvraag",
    "verwijder_voorbeeldvraag",
    "test_voorbeeldvraag",
    "haal_datamodel",
]
