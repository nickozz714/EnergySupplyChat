from fastapi import APIRouter, HTTPException

from app.core.schemas.settings import (
    AgentInstructionInput,
    AgentInstructionSchema,
    TableMetadataSchema,
    ExampleQuestionInput,
    ExampleQuestionSchema,
    ExampleQuestionTestResult,
)
from app.core.services import settings_service

router = APIRouter()


@router.get("/settings/agent-instruction", response_model=AgentInstructionSchema | None)
def agent_instruction():
    return settings_service.get_agent_instruction()


@router.put("/settings/agent-instruction", response_model=AgentInstructionSchema)
def update_agent_instruction(invoer: AgentInstructionInput):
    try:
        return settings_service.update_agent_instruction(invoer.instruction)
    except settings_service.EmptyInstructionError as fout:
        raise HTTPException(status_code=400, detail=str(fout)) from fout


@router.get("/settings/example-questions", response_model=list[ExampleQuestionSchema])
def example_questions():
    return settings_service.get_example_questions()


@router.post("/settings/example-questions", response_model=ExampleQuestionSchema, status_code=201)
def add_example_question(invoer: ExampleQuestionInput):
    return settings_service.add_example_question(invoer.question, invoer.example_sql)


@router.put("/settings/example-questions/{example_question_id}", response_model=ExampleQuestionSchema)
def update_example_question(example_question_id: int, invoer: ExampleQuestionInput):
    bijgewerkt = settings_service.update_example_question(
        example_question_id, invoer.question, invoer.example_sql
    )
    if bijgewerkt is None:
        raise HTTPException(status_code=404, detail="VoorbeeldVraag niet gevonden")
    return bijgewerkt


@router.delete("/settings/example-questions/{example_question_id}", status_code=204)
def delete_example_question(example_question_id: int):
    verwijderd = settings_service.delete_example_question(example_question_id)
    if not verwijderd:
        raise HTTPException(status_code=404, detail="VoorbeeldVraag niet gevonden")


@router.post(
    "/settings/example-questions/{example_question_id}/test",
    response_model=ExampleQuestionTestResult,
)
def test_example_question(example_question_id: int):
    try:
        resultaat = settings_service.test_example_question(example_question_id)
    except settings_service.UnsafeQueryError as fout:
        raise HTTPException(status_code=400, detail=str(fout)) from fout
    if resultaat is None:
        raise HTTPException(status_code=404, detail="VoorbeeldVraag niet gevonden")
    return resultaat


@router.get("/settings/data-model", response_model=list[TableMetadataSchema])
def data_model():
    return settings_service.get_data_model()
