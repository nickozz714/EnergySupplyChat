from fastapi.testclient import TestClient

from app.api.main import app
from app.core.services import settings_service


def test_get_en_put_agent_instructie_via_api():
    client = TestClient(app)
    oorspronkelijk = client.get("/settings/agent-instruction").json()

    try:
        response = client.put(
            "/settings/agent-instruction", json={"instruction": "API-testinstructie ENER-11."}
        )
        assert response.status_code == 200
        assert response.json()["instruction"] == "API-testinstructie ENER-11."

        opnieuw = client.get("/settings/agent-instruction").json()
        assert opnieuw["instruction"] == "API-testinstructie ENER-11."
    finally:
        settings_service.update_agent_instruction(oorspronkelijk["instruction"])


def test_put_lege_agent_instructie_geeft_400():
    client = TestClient(app)
    response = client.put("/settings/agent-instruction", json={"instruction": "   "})
    assert response.status_code == 400
    assert "leeg" in response.json()["detail"].lower()


def test_voorbeeldvraag_crud_via_api():
    client = TestClient(app)
    aantal_voor = len(client.get("/settings/example-questions").json())

    response = client.post(
        "/settings/example-questions",
        json={"question": "API-testvraag?", "example_sql": "SELECT 1"},
    )
    assert response.status_code == 201
    nieuwe_id = response.json()["id"]

    lijst = client.get("/settings/example-questions").json()
    assert len(lijst) == aantal_voor + 1

    verwijder_response = client.delete(f"/settings/example-questions/{nieuwe_id}")
    assert verwijder_response.status_code == 204

    lijst_na = client.get("/settings/example-questions").json()
    assert len(lijst_na) == aantal_voor


def test_verwijder_onbekende_voorbeeldvraag_geeft_404():
    client = TestClient(app)
    response = client.delete("/settings/example-questions/-1")
    assert response.status_code == 404
