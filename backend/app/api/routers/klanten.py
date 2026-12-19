from fastapi import APIRouter, HTTPException

from app.core.schemas.klant import ContactmomentBerichtOverzicht, KlantOverzicht, KlantSamenvatting, MetingOverzicht
from app.core.services import klant_service

router = APIRouter()


@router.get("/klanten", response_model=list[KlantSamenvatting])
def lijst_klanten():
    return klant_service.list_klanten()


@router.get("/klanten/{klant_id}", response_model=KlantOverzicht)
def klant_detail(klant_id: int):
    klant = klant_service.get_klant_overzicht(klant_id)
    if klant is None:
        raise HTTPException(status_code=404, detail="Klant niet gevonden")
    return klant


@router.get(
    "/klanten/{klant_id}/aansluitingen/{aansluiting_id}/metingen",
    response_model=list[MetingOverzicht],
)
def aansluiting_metingen(klant_id: int, aansluiting_id: int):
    metingen = klant_service.get_metingen_voor_aansluiting(klant_id, aansluiting_id)
    if metingen is None:
        raise HTTPException(status_code=404, detail="Aansluiting niet gevonden")
    return metingen


@router.get(
    "/klanten/{klant_id}/contactmomenten/{contactmoment_id}/berichten",
    response_model=list[ContactmomentBerichtOverzicht],
)
def contactmoment_berichten(klant_id: int, contactmoment_id: int):
    berichten = klant_service.get_contactmoment_berichten(klant_id, contactmoment_id)
    if berichten is None:
        raise HTTPException(status_code=404, detail="Contactmoment niet gevonden")
    return berichten
