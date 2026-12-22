"""Metadata lookup (ENER-7, Core/Components).

Formatteert TableMetadata/ColumnMetadata/ExampleQuestion tot promptteksten voor
het taalmodel, en parseert de tabelselectie die het model teruggeeft. Puur
tekst-in/tekst-uit: geen databasetoegang (die zit in Core/Repository) en geen
weet van de chat-pipeline zelf, zodat dit component ook door andere services
(bv. een toekomstig metadata-overzicht) herbruikt kan worden.
"""
import json
import re

from app.core.models import ColumnMetadata, TableMetadata, ExampleQuestion

_FENCE_PATTERN = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def format_tables(tables: list[TableMetadata]) -> str:
    return "\n".join(f"- {t.table_name}: {t.purpose or ''}" for t in tables)


def format_columns(columns: list[ColumnMetadata]) -> str:
    regels = []
    for k in columns:
        relatie = f" ({k.relations})" if k.relations else ""
        regels.append(f"- {k.table.table_name}.{k.column_name}{relatie}: {k.purpose or ''}")
    return "\n".join(regels)


def format_example_questions(examples: list[ExampleQuestion]) -> str:
    return "\n\n".join(f"Vraag: {v.question}\nSQL: {v.example_sql}" for v in examples)


def parse_table_selection(answer: str, known_table_names: list[str]) -> list[str]:
    """Leest `{"tabellen": [...]}` uit het modelantwoord.

    Houdt alleen namen over die ook echt bestaan; valt terug op alle bekende
    tabellen als het antwoord niet te parsen is of niets bruikbaars oplevert,
    zodat de pijplijn nooit doodloopt op een misvormd modelantwoord.
    """
    try:
        schoon = _FENCE_PATTERN.sub("", answer.strip()).strip()
        data = json.loads(schoon)
        namen = data.get("tabellen", [])
    except (json.JSONDecodeError, AttributeError, TypeError):
        namen = []

    gekozen = [naam for naam in namen if naam in known_table_names]
    return gekozen or list(known_table_names)
