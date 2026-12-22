from fastapi import APIRouter, HTTPException

from app.core.schemas.customer import InteractionMessageOverview, CustomerOverview, CustomerSummary, ReadingOverview
from app.core.services import customer_service

router = APIRouter()


@router.get("/customers", response_model=list[CustomerSummary])
def list_customers():
    return customer_service.list_customers()


@router.get("/customers/{customer_id}", response_model=CustomerOverview)
def customer_detail(customer_id: int):
    customer = customer_service.get_customer_overview(customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Klant niet gevonden")
    return customer


@router.get(
    "/customers/{customer_id}/connections/{connection_id}/readings",
    response_model=list[ReadingOverview],
)
def connection_readings(customer_id: int, connection_id: int):
    readings = customer_service.get_readings_for_connection(customer_id, connection_id)
    if readings is None:
        raise HTTPException(status_code=404, detail="Aansluiting niet gevonden")
    return readings


@router.get(
    "/customers/{customer_id}/interactions/{interaction_id}/messages",
    response_model=list[InteractionMessageOverview],
)
def interaction_messages(customer_id: int, interaction_id: int):
    messages = customer_service.get_interaction_messages(customer_id, interaction_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Contactmoment niet gevonden")
    return messages
