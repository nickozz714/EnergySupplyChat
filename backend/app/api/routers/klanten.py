from fastapi import APIRouter, HTTPException

from app.core.schemas.klant import KlantOverzicht, KlantSamenvatting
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
