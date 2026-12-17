from fastapi import APIRouter

from app.core.schemas.chat import ChatAntwoord, ChatVraag
from app.core.services import chat_agent_service

router = APIRouter()


@router.post("/chat", response_model=ChatAntwoord)
def stel_vraag(chatvraag: ChatVraag):
    return chat_agent_service.verwerk_chatvraag(
        vraag=chatvraag.vraag,
        sessie_id=chatvraag.sessie_id,
        klant_id=chatvraag.klant_id,
    )
