"""SQL-veiligheidscontrole (ENER-7, Core/Components).

Harde regel uit ARCHITECTUUR.md: een door de chat-agent gegenereerde query
wordt nooit rechtstreeks uitgevoerd. Deze controle staat dat alleen toe als de
query (1) een enkel statement is, (2) met SELECT begint, (3) geen DDL/DML-
trefwoorden bevat, en (4) een LIMIT heeft (anders wordt die afgedwongen).
Herbruikbaar component: geen databasetoegang, geen services-specifieke kennis.
"""
import re

STANDAARD_LIMIET = 100

_VERBODEN_TREFWOORDEN = (
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "REPLACE",
    "CREATE", "GRANT", "REVOKE", "CALL", "EXEC", "EXECUTE", "SET", "USE",
    "LOCK", "UNLOCK", "ATTACH", "LOAD", "OUTFILE", "DUMPFILE", "INFILE",
)

_LIMIT_PATROON = re.compile(r"\blimit\s+\d+", re.IGNORECASE)
_FENCE_PATROON = re.compile(r"^```(?:sql)?\s*|\s*```$", re.IGNORECASE)


class OnveiligeQueryError(Exception):
    """Gegooid als een gegenereerde query de veiligheidscontrole niet doorstaat."""


def controleer_select_query(sql: str, standaard_limiet: int = STANDAARD_LIMIET) -> str:
    """Valideert `sql` en geeft de (evt. met LIMIT aangevulde) query terug.

    Gooit OnveiligeQueryError zodra de query niet aan de regel voldoet; de
    aanroeper moet die query dan weigeren en niet uitvoeren.
    """
    schoon = _FENCE_PATROON.sub("", sql.strip()).strip()

    if not schoon:
        raise OnveiligeQueryError("Lege query.")

    zonder_afsluiting = schoon.rstrip(";").strip()
    if ";" in zonder_afsluiting:
        raise OnveiligeQueryError("Meerdere SQL-statements zijn niet toegestaan.")

    if not re.match(r"(?is)^select\b", zonder_afsluiting):
        raise OnveiligeQueryError("Alleen SELECT-queries zijn toegestaan.")

    bovenkant = zonder_afsluiting.upper()
    for woord in _VERBODEN_TREFWOORDEN:
        if re.search(rf"\b{woord}\b", bovenkant):
            raise OnveiligeQueryError(f"Verboden trefwoord in query: {woord}.")

    if not _LIMIT_PATROON.search(zonder_afsluiting):
        zonder_afsluiting = f"{zonder_afsluiting} LIMIT {standaard_limiet}"

    return zonder_afsluiting
