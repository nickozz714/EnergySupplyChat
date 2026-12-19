from fastapi import APIRouter, HTTPException

from app.core.schemas.instellingen import (
    AgentInstructieInvoer,
    AgentInstructieSchema,
    TabelMetadataSchema,
    VoorbeeldVraagInvoer,
    VoorbeeldVraagSchema,
    VoorbeeldVraagTestResultaat,
)
from app.core.services import instellingen_service

router = APIRouter()


@router.get("/instellingen/agent-instructie", response_model=AgentInstructieSchema | None)
def agent_instructie():
    return instellingen_service.haal_agent_instructie()


@router.put("/instellingen/agent-instructie", response_model=AgentInstructieSchema)
def wijzig_agent_instructie(invoer: AgentInstructieInvoer):
    try:
        return instellingen_service.wijzig_agent_instructie(invoer.instructie)
    except instellingen_service.LegeInstructieError as fout:
        raise HTTPException(status_code=400, detail=str(fout)) from fout


@router.get("/instellingen/voorbeeldvragen", response_model=list[VoorbeeldVraagSchema])
def voorbeeldvragen():
    return instellingen_service.haal_voorbeeldvragen()


@router.post("/instellingen/voorbeeldvragen", response_model=VoorbeeldVraagSchema, status_code=201)
def voeg_voorbeeldvraag_toe(invoer: VoorbeeldVraagInvoer):
    return instellingen_service.voeg_voorbeeldvraag_toe(invoer.vraag, invoer.voorbeeld_sql)


@router.put("/instellingen/voorbeeldvragen/{voorbeeldvraag_id}", response_model=VoorbeeldVraagSchema)
def wijzig_voorbeeldvraag(voorbeeldvraag_id: int, invoer: VoorbeeldVraagInvoer):
    bijgewerkt = instellingen_service.wijzig_voorbeeldvraag(
        voorbeeldvraag_id, invoer.vraag, invoer.voorbeeld_sql
    )
    if bijgewerkt is None:
        raise HTTPException(status_code=404, detail="VoorbeeldVraag niet gevonden")
    return bijgewerkt


@router.delete("/instellingen/voorbeeldvragen/{voorbeeldvraag_id}", status_code=204)
def verwijder_voorbeeldvraag(voorbeeldvraag_id: int):
    verwijderd = instellingen_service.verwijder_voorbeeldvraag(voorbeeldvraag_id)
    if not verwijderd:
        raise HTTPException(status_code=404, detail="VoorbeeldVraag niet gevonden")


@router.post(
    "/instellingen/voorbeeldvragen/{voorbeeldvraag_id}/test",
    response_model=VoorbeeldVraagTestResultaat,
)
def test_voorbeeldvraag(voorbeeldvraag_id: int):
    try:
        resultaat = instellingen_service.test_voorbeeldvraag(voorbeeldvraag_id)
    except instellingen_service.OnveiligeQueryError as fout:
        raise HTTPException(status_code=400, detail=str(fout)) from fout
    if resultaat is None:
        raise HTTPException(status_code=404, detail="VoorbeeldVraag niet gevonden")
    return resultaat


@router.get("/instellingen/datamodel", response_model=list[TabelMetadataSchema])
def datamodel():
    return instellingen_service.haal_datamodel()
