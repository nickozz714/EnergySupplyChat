from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.models import (
    Account,
    Aansluiting,
    Contactmoment,
    ContactmomentBericht,
    Contract,
    Klant,
    Meting,
    MetingRichting,
)


def get_klanten(session: Session, naam: str | None = None) -> list[Klant]:
    query = session.query(Klant)
    if naam:
        query = query.filter(Klant.naam.ilike(f"%{naam}%"))
    return query.order_by(Klant.naam).all()


def get_klant_met_details(session: Session, klant_id: int) -> Klant | None:
    return (
        session.query(Klant)
        .options(
            selectinload(Klant.accounts)
            .selectinload(Account.contracten)
            .selectinload(Contract.aansluitingen),
            selectinload(Klant.facturen),
            selectinload(Klant.contactmomenten),
        )
        .filter(Klant.id == klant_id)
        .first()
    )


def get_metingen_samenvatting_per_aansluiting(
    session: Session, aansluiting_ids: list[int]
) -> dict[int, tuple[int, object, object, object]]:
    """Samenvatting van het verbruik (richting 'verbruik') per aansluiting."""
    if not aansluiting_ids:
        return {}

    rijen = (
        session.query(
            Meting.aansluiting_id,
            func.count(Meting.id),
            func.min(Meting.tijdstip),
            func.max(Meting.tijdstip),
            func.sum(Meting.waarde),
        )
        .filter(
            Meting.aansluiting_id.in_(aansluiting_ids),
            Meting.richting == MetingRichting.verbruik,
        )
        .group_by(Meting.aansluiting_id)
        .all()
    )
    return {
        aansluiting_id: (aantal, eerste, laatste, totaal)
        for aansluiting_id, aantal, eerste, laatste, totaal in rijen
    }


def get_aansluiting_voor_klant(session: Session, klant_id: int, aansluiting_id: int) -> Aansluiting | None:
    """Haalt een aansluiting alleen op als die daadwerkelijk bij deze klant hoort."""
    return (
        session.query(Aansluiting)
        .join(Contract, Aansluiting.contract_id == Contract.id)
        .join(Account, Contract.account_id == Account.id)
        .filter(Account.klant_id == klant_id, Aansluiting.id == aansluiting_id)
        .first()
    )


def get_metingen_voor_aansluiting(session: Session, aansluiting_id: int, limiet: int = 24) -> list[Meting]:
    """Laatste `limiet` verbruiksmetingen, chronologisch (oudste eerst)."""
    recentste = (
        session.query(Meting)
        .filter(Meting.aansluiting_id == aansluiting_id, Meting.richting == MetingRichting.verbruik)
        .order_by(Meting.tijdstip.desc())
        .limit(limiet)
        .all()
    )
    return list(reversed(recentste))


def get_contactmoment_voor_klant(session: Session, klant_id: int, contactmoment_id: int) -> Contactmoment | None:
    """Haalt een contactmoment alleen op als het daadwerkelijk bij deze klant hoort."""
    return (
        session.query(Contactmoment)
        .filter(Contactmoment.id == contactmoment_id, Contactmoment.klant_id == klant_id)
        .first()
    )


def get_berichten_voor_contactmoment(session: Session, contactmoment_id: int) -> list[ContactmomentBericht]:
    return (
        session.query(ContactmomentBericht)
        .filter(ContactmomentBericht.contactmoment_id == contactmoment_id)
        .order_by(ContactmomentBericht.tijdstip)
        .all()
    )
