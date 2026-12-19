import pytest

from app.core.components.sql_veiligheid import OnveiligeQueryError, controleer_select_query


def test_voegt_limit_toe_als_die_ontbreekt():
    resultaat = controleer_select_query("SELECT * FROM klant")
    assert "LIMIT 100" in resultaat


def test_laat_bestaande_limit_staan():
    resultaat = controleer_select_query("SELECT * FROM klant LIMIT 5")
    assert resultaat.count("LIMIT") == 1
    assert "LIMIT 5" in resultaat


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM klant",
        "UPDATE klant SET naam = 'x'",
        "DROP TABLE klant",
        "SELECT * FROM klant; DROP TABLE klant;",
        "INSERT INTO klant (naam) VALUES ('x')",
        "",
    ],
)
def test_weigert_onveilige_queries(sql):
    with pytest.raises(OnveiligeQueryError):
        controleer_select_query(sql)


def test_strip_markdown_fences():
    resultaat = controleer_select_query("```sql\nSELECT * FROM klant LIMIT 1\n```")
    assert resultaat.startswith("SELECT")
