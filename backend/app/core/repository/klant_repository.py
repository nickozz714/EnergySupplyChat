from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.models import Account, Contract, Klant, Meting


def get_klanten(session: Session) -> list[Klant]:
    return session.query(Klant).order_by(Klant.naam).all()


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
        .filter(Meting.aansluiting_id.in_(aansluiting_ids))
        .group_by(Meting.aansluiting_id)
        .all()
    )
    return {
        aansluiting_id: (aantal, eerste, laatste, totaal)
        for aansluiting_id, aantal, eerste, laatste, totaal in rijen
    }
