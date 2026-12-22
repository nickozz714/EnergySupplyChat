from fastapi import APIRouter

from app.core.schemas.chat import ChatAnswer, ChatQuestion
from app.core.services import chat_agent_service

router = APIRouter()


@router.post("/chat", response_model=ChatAnswer)
def ask_question(chat_question: ChatQuestion):
    return chat_agent_service.process_chat_question(
        question=chat_question.question,
        session_id=chat_question.session_id,
        customer_id=chat_question.customer_id,
    )
