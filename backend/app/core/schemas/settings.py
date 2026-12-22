from typing import Any

from pydantic import BaseModel, ConfigDict


class AgentInstructionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    instruction: str


class AgentInstructionInput(BaseModel):
    instruction: str


class ExampleQuestionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    example_sql: str


class ExampleQuestionInput(BaseModel):
    question: str
    example_sql: str


class ExampleQuestionTestResult(BaseModel):
    columns: list[str]
    rows: list[dict[str, Any]]


class ColumnMetadataSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    column_name: str
    purpose: str | None
    relations: str | None


class TableMetadataSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    table_name: str
    purpose: str | None
    columns: list[ColumnMetadataSchema]
