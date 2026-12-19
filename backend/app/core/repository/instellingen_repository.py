from sqlalchemy.orm import Session, selectinload

from app.core.models import AgentInstructie, TabelMetadata, VoorbeeldVraag


def haal_actieve_agent_instructie(session: Session) -> AgentInstructie | None:
    return (
        session.query(AgentInstructie)
        .filter(AgentInstructie.actief.is_(True))
        .order_by(AgentInstructie.id.desc())
        .first()
    )


def stel_agent_instructie_in(session: Session, instructie: str) -> AgentInstructie:
    """Werkt de actieve AgentInstructie bij, of maakt er één aan als die nog
    niet bestaat. Er is bewust telkens maximaal één actieve rij (geen
    geschiedenis), zodat de chat-pipeline altijd via dezelfde query de actuele
    instructie vindt."""
    actieve = haal_actieve_agent_instructie(session)
    if actieve is None:
        actieve = AgentInstructie(instructie=instructie, actief=True)
        session.add(actieve)
    else:
        actieve.instructie = instructie
    session.flush()
    return actieve


def haal_voorbeeldvragen(session: Session) -> list[VoorbeeldVraag]:
    return session.query(VoorbeeldVraag).order_by(VoorbeeldVraag.id).all()


def haal_voorbeeldvraag(session: Session, voorbeeldvraag_id: int) -> VoorbeeldVraag | None:
    return session.query(VoorbeeldVraag).filter(VoorbeeldVraag.id == voorbeeldvraag_id).one_or_none()


def maak_voorbeeldvraag(session: Session, vraag: str, voorbeeld_sql: str) -> VoorbeeldVraag:
    nieuwe = VoorbeeldVraag(vraag=vraag, voorbeeld_sql=voorbeeld_sql)
    session.add(nieuwe)
    session.flush()
    return nieuwe


def wijzig_voorbeeldvraag(
    session: Session, voorbeeldvraag_id: int, vraag: str, voorbeeld_sql: str
) -> VoorbeeldVraag | None:
    bestaande = haal_voorbeeldvraag(session, voorbeeldvraag_id)
    if bestaande is None:
        return None
    bestaande.vraag = vraag
    bestaande.voorbeeld_sql = voorbeeld_sql
    session.flush()
    return bestaande


def verwijder_voorbeeldvraag(session: Session, voorbeeldvraag_id: int) -> bool:
    aantal = (
        session.query(VoorbeeldVraag)
        .filter(VoorbeeldVraag.id == voorbeeldvraag_id)
        .delete()
    )
    return aantal > 0


def haal_alle_tabel_metadata(session: Session) -> list[TabelMetadata]:
    return (
        session.query(TabelMetadata)
        .options(selectinload(TabelMetadata.kolommen))
        .order_by(TabelMetadata.tabelnaam)
        .all()
    )
