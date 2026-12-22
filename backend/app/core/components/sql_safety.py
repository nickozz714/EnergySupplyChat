"""SQL safety check (ENER-7, Core/Components).

Harde regel uit ARCHITECTURE.md: een door de chat-agent gegenereerde query
wordt nooit rechtstreeks uitgevoerd. Deze controle staat dat alleen toe als de
query (1) een enkel statement is, (2) met SELECT begint, (3) geen DDL/DML-
trefwoorden bevat, en (4) een LIMIT heeft (anders wordt die afgedwongen).
Herbruikbaar component: geen databasetoegang, geen services-specifieke kennis.
"""
import re

DEFAULT_LIMIT = 100

_FORBIDDEN_KEYWORDS = (
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "REPLACE",
    "CREATE", "GRANT", "REVOKE", "CALL", "EXEC", "EXECUTE", "SET", "USE",
    "LOCK", "UNLOCK", "ATTACH", "LOAD", "OUTFILE", "DUMPFILE", "INFILE",
)

_LIMIT_PATTERN = re.compile(r"\blimit\s+\d+", re.IGNORECASE)
_FENCE_PATTERN = re.compile(r"^```(?:sql)?\s*|\s*```$", re.IGNORECASE)


class UnsafeQueryError(Exception):
    """Gegooid als een gegenereerde query de veiligheidscontrole niet doorstaat."""


def validate_select_query(sql: str, default_limit: int = DEFAULT_LIMIT) -> str:
    """Valideert `sql` en geeft de (evt. met LIMIT aangevulde) query terug.

    Gooit UnsafeQueryError zodra de query niet aan de regel voldoet; de
    aanroeper moet die query dan weigeren en niet uitvoeren.
    """
    schoon = _FENCE_PATTERN.sub("", sql.strip()).strip()

    if not schoon:
        raise UnsafeQueryError("Lege query.")

    zonder_afsluiting = schoon.rstrip(";").strip()
    if ";" in zonder_afsluiting:
        raise UnsafeQueryError("Meerdere SQL-statements zijn niet toegestaan.")

    if not re.match(r"(?is)^select\b", zonder_afsluiting):
        raise UnsafeQueryError("Alleen SELECT-queries zijn toegestaan.")

    bovenkant = zonder_afsluiting.upper()
    for woord in _FORBIDDEN_KEYWORDS:
        if re.search(rf"\b{woord}\b", bovenkant):
            raise UnsafeQueryError(f"Verboden trefwoord in query: {woord}.")

    if not _LIMIT_PATTERN.search(zonder_afsluiting):
        zonder_afsluiting = f"{zonder_afsluiting} LIMIT {default_limit}"

    return zonder_afsluiting
