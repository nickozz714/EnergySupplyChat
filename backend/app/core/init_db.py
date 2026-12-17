from app.core.db import Base, engine
from app.core import models  # noqa: F401  zorgt dat alle modellen bij Base.metadata geregistreerd zijn


def init_db():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print("Database-tabellen aangemaakt.")
