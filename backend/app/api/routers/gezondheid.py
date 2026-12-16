from fastapi import APIRouter
from sqlalchemy import text

from app.core.db import engine

router = APIRouter()


@router.get("/gezondheid")
def gezondheid():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}
