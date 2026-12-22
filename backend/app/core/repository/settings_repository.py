from sqlalchemy.orm import Session, selectinload

from app.core.models import AgentInstruction, TableMetadata, ExampleQuestion


def get_active_agent_instruction(session: Session) -> AgentInstruction | None:
    return (
        session.query(AgentInstruction)
        .filter(AgentInstruction.active.is_(True))
        .order_by(AgentInstruction.id.desc())
        .first()
    )


def set_agent_instruction(session: Session, instruction: str) -> AgentInstruction:
    """Werkt de actieve AgentInstruction bij, of maakt er één aan als die nog
    niet bestaat. Er is bewust telkens maximaal één actieve rij (geen
    geschiedenis), zodat de chat-pipeline altijd via dezelfde query de actuele
    instructie vindt."""
    active = get_active_agent_instruction(session)
    if active is None:
        active = AgentInstruction(instruction=instruction, active=True)
        session.add(active)
    else:
        active.instruction = instruction
    session.flush()
    return active


def get_example_questions(session: Session) -> list[ExampleQuestion]:
    return session.query(ExampleQuestion).order_by(ExampleQuestion.id).all()


def get_example_question(session: Session, example_question_id: int) -> ExampleQuestion | None:
    return session.query(ExampleQuestion).filter(ExampleQuestion.id == example_question_id).one_or_none()


def create_example_question(session: Session, question: str, example_sql: str) -> ExampleQuestion:
    nieuwe = ExampleQuestion(question=question, example_sql=example_sql)
    session.add(nieuwe)
    session.flush()
    return nieuwe


def update_example_question(
    session: Session, example_question_id: int, question: str, example_sql: str
) -> ExampleQuestion | None:
    bestaande = get_example_question(session, example_question_id)
    if bestaande is None:
        return None
    bestaande.question = question
    bestaande.example_sql = example_sql
    session.flush()
    return bestaande


def delete_example_question(session: Session, example_question_id: int) -> bool:
    aantal = (
        session.query(ExampleQuestion)
        .filter(ExampleQuestion.id == example_question_id)
        .delete()
    )
    return aantal > 0


def get_all_table_metadata(session: Session) -> list[TableMetadata]:
    return (
        session.query(TableMetadata)
        .options(selectinload(TableMetadata.columns))
        .order_by(TableMetadata.table_name)
        .all()
    )
