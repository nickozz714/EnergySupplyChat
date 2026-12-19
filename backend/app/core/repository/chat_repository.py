from sqlalchemy import text
from sqlalchemy.orm import Session, selectinload

from app.core.db import ReadOnlySessionLocal
from app.core.models import (
    Afzender,
    AgentInstructie,
    Contactmoment,
    ContactmomentBericht,
    KolomMetadata,
    TabelMetadata,
    VoorbeeldVraag,
)


def haal_tabel_metadata(session: Session) -> list[TabelMetadata]:
    return session.query(TabelMetadata).order_by(TabelMetadata.tabelnaam).all()


def haal_kolom_metadata_voor_tabellen(session: Session, tabelnamen: list[str]) -> list[KolomMetadata]:
    if not tabelnamen:
        return []
    return (
        session.query(KolomMetadata)
        .options(selectinload(KolomMetadata.tabel))
        .join(TabelMetadata)
        .filter(TabelMetadata.tabelnaam.in_(tabelnamen))
        .order_by(TabelMetadata.tabelnaam, KolomMetadata.id)
        .all()
    )


def haal_voorbeeldvragen(session: Session, limiet: int = 10) -> list[VoorbeeldVraag]:
    return session.query(VoorbeeldVraag).order_by(VoorbeeldVraag.id).limit(limiet).all()


def haal_actieve_agent_instructie(session: Session) -> AgentInstructie | None:
    return (
        session.query(AgentInstructie)
        .filter(AgentInstructie.actief.is_(True))
        .order_by(AgentInstructie.id.desc())
        .first()
    )


def voer_veilige_select_uit(sql: str) -> tuple[list[str], list[tuple]]:
    """Voert een reeds door de SQL-veiligheidscontrole goedgekeurde SELECT uit.

    Gebruikt een eigen, niet-pooled read-only sessie (zie app.core.db) zodat
    elke uitvoering hard op databaseniveau read-only is, los van de
    gebruikersrechten en los van de sessies die de rest van de app gebruikt.
    """
    with ReadOnlySessionLocal() as session:
        resultaat = session.execute(text(sql))
        kolommen = list(resultaat.keys())
        rijen = [tuple(rij) for rij in resultaat.fetchall()]
        return kolommen, rijen


def haal_contactmoment_bij_sessie(session: Session, sessie_id: str) -> Contactmoment | None:
    return (
        session.query(Contactmoment)
        .options(selectinload(Contactmoment.berichten))
        .filter(Contactmoment.sessie_id == sessie_id)
        .one_or_none()
    )


def maak_contactmoment(session: Session, sessie_id: str, klant_id: int | None) -> Contactmoment:
    contactmoment = Contactmoment(sessie_id=sessie_id, klant_id=klant_id)
    session.add(contactmoment)
    session.flush()
    return contactmoment


def voeg_bericht_toe(
    session: Session, contactmoment: Contactmoment, afzender: Afzender, tekst: str
) -> ContactmomentBericht:
    bericht = ContactmomentBericht(contactmoment_id=contactmoment.id, afzender=afzender, tekst=tekst)
    session.add(bericht)
    session.flush()
    return bericht


def werk_samenvatting_bij(session: Session, contactmoment: Contactmoment, samenvatting: str) -> None:
    contactmoment.samenvatting = samenvatting
    session.flush()
