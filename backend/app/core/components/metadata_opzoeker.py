"""Metadata-opzoeker (ENER-7, Core/Components).

Formatteert TabelMetadata/KolomMetadata/VoorbeeldVraag tot promptteksten voor
het taalmodel, en parseert de tabelselectie die het model teruggeeft. Puur
tekst-in/tekst-uit: geen databasetoegang (die zit in Core/Repository) en geen
weet van de chat-pipeline zelf, zodat dit component ook door andere services
(bv. een toekomstig metadata-overzicht) herbruikt kan worden.
"""
import json
import re

from app.core.models import KolomMetadata, TabelMetadata, VoorbeeldVraag

_FENCE_PATROON = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def formatteer_tabellen(tabellen: list[TabelMetadata]) -> str:
    return "\n".join(f"- {t.tabelnaam}: {t.doel or ''}" for t in tabellen)


def formatteer_kolommen(kolommen: list[KolomMetadata]) -> str:
    regels = []
    for k in kolommen:
        relatie = f" ({k.relaties})" if k.relaties else ""
        regels.append(f"- {k.tabel.tabelnaam}.{k.kolomnaam}{relatie}: {k.doel or ''}")
    return "\n".join(regels)


def formatteer_voorbeeldvragen(voorbeelden: list[VoorbeeldVraag]) -> str:
    return "\n\n".join(f"Vraag: {v.vraag}\nSQL: {v.voorbeeld_sql}" for v in voorbeelden)


def parse_tabelselectie(antwoord: str, bekende_tabelnamen: list[str]) -> list[str]:
    """Leest `{"tabellen": [...]}` uit het modelantwoord.

    Houdt alleen namen over die ook echt bestaan; valt terug op alle bekende
    tabellen als het antwoord niet te parsen is of niets bruikbaars oplevert,
    zodat de pijplijn nooit doodloopt op een misvormd modelantwoord.
    """
    try:
        schoon = _FENCE_PATROON.sub("", antwoord.strip()).strip()
        data = json.loads(schoon)
        namen = data.get("tabellen", [])
    except (json.JSONDecodeError, AttributeError, TypeError):
        namen = []

    gekozen = [naam for naam in namen if naam in bekende_tabelnamen]
    return gekozen or list(bekende_tabelnamen)
