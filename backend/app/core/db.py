import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool

MYSQL_HOST = os.getenv("MYSQL_HOST", "mysql")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_USER = os.getenv("MYSQL_USER", "app")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "app_wachtwoord")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "energysupplychat")

DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

# Read-only pad voor door de chat-agent gegenereerde SELECT-queries (ENER-7).
# Idealiter draait dit onder een eigen MySQL-gebruiker met alleen SELECT-rechten
# (MYSQL_READONLY_USER/MYSQL_READONLY_PASSWORD); valt terug op de app-gebruiker
# als die niet gezet zijn (zie opmerking op ENER-7: de beschikbare app-gebruiker
# in dit lab heeft geen CREATE USER/GRANT-rechten om zo'n gebruiker zelf aan te
# maken). Elke connectie wordt bij het opzetten hard op
# "SET SESSION TRANSACTION READ ONLY" gezet, zodat MySQL zelf elke schrijfpoging
# weigert, ongeacht de rechten van de onderliggende gebruiker. NullPool: geen
# hergebruik van connecties, dus geen lekkende read-only-state naar andere code.
MYSQL_READONLY_USER = os.getenv("MYSQL_READONLY_USER", MYSQL_USER)
MYSQL_READONLY_PASSWORD = os.getenv("MYSQL_READONLY_PASSWORD", MYSQL_PASSWORD)
READONLY_DATABASE_URL = (
    f"mysql+pymysql://{MYSQL_READONLY_USER}:{MYSQL_READONLY_PASSWORD}"
    f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
)

readonly_engine = create_engine(READONLY_DATABASE_URL, poolclass=NullPool)


@event.listens_for(readonly_engine, "connect")
def _forceer_alleen_lezen(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("SET SESSION TRANSACTION READ ONLY")
    cursor.close()


ReadOnlySessionLocal = sessionmaker(bind=readonly_engine, autoflush=False, autocommit=False)
