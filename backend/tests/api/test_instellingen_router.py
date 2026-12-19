from fastapi.testclient import TestClient

from app.api.main import app
from app.core.services import instellingen_service


def test_get_en_put_agent_instructie_via_api():
    client = TestClient(app)
    oorspronkelijk = client.get("/instellingen/agent-instructie").json()

    try:
        response = client.put(
            "/instellingen/agent-instructie", json={"instructie": "API-testinstructie ENER-11."}
        )
        assert response.status_code == 200
        assert response.json()["instructie"] == "API-testinstructie ENER-11."

        opnieuw = client.get("/instellingen/agent-instructie").json()
        assert opnieuw["instructie"] == "API-testinstructie ENER-11."
    finally:
        instellingen_service.wijzig_agent_instructie(oorspronkelijk["instructie"])


def test_put_lege_agent_instructie_geeft_400():
    client = TestClient(app)
    response = client.put("/instellingen/agent-instructie", json={"instructie": "   "})
    assert response.status_code == 400
    assert "leeg" in response.json()["detail"].lower()


def test_voorbeeldvraag_crud_via_api():
    client = TestClient(app)
    aantal_voor = len(client.get("/instellingen/voorbeeldvragen").json())

    response = client.post(
        "/instellingen/voorbeeldvragen",
        json={"vraag": "API-testvraag?", "voorbeeld_sql": "SELECT 1"},
    )
    assert response.status_code == 201
    nieuwe_id = response.json()["id"]

    lijst = client.get("/instellingen/voorbeeldvragen").json()
    assert len(lijst) == aantal_voor + 1

    verwijder_response = client.delete(f"/instellingen/voorbeeldvragen/{nieuwe_id}")
    assert verwijder_response.status_code == 204

    lijst_na = client.get("/instellingen/voorbeeldvragen").json()
    assert len(lijst_na) == aantal_voor


def test_verwijder_onbekende_voorbeeldvraag_geeft_404():
    client = TestClient(app)
    response = client.delete("/instellingen/voorbeeldvragen/-1")
    assert response.status_code == 404
