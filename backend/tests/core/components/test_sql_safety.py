import pytest

from app.core.components.sql_safety import UnsafeQueryError, validate_select_query


def test_voegt_limit_toe_als_die_ontbreekt():
    resultaat = validate_select_query("SELECT * FROM customer")
    assert "LIMIT 100" in resultaat


def test_laat_bestaande_limit_staan():
    resultaat = validate_select_query("SELECT * FROM customer LIMIT 5")
    assert resultaat.count("LIMIT") == 1
    assert "LIMIT 5" in resultaat


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM customer",
        "UPDATE customer SET name = 'x'",
        "DROP TABLE customer",
        "SELECT * FROM customer; DROP TABLE customer;",
        "INSERT INTO customer (name) VALUES ('x')",
        "",
    ],
)
def test_weigert_onveilige_queries(sql):
    with pytest.raises(UnsafeQueryError):
        validate_select_query(sql)


def test_strip_markdown_fences():
    resultaat = validate_select_query("```sql\nSELECT * FROM customer LIMIT 1\n```")
    assert resultaat.startswith("SELECT")
