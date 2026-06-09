from fastapi.testclient import TestClient

from web_ui import app as app_module

client = TestClient(app_module.app)


def test_index_serves_workflow_ui():
    response = client.get("/")

    assert response.status_code == 200
    assert "Stage 5 · A2A Workflow Console" in response.text


def test_query_validates_short_question():
    response = client.post("/api/v1/queries", json={"question": "bad"})

    assert response.status_code == 422


def test_query_returns_answer_and_latency(monkeypatch):
    async def fake_discover(task: str) -> str:
        return "http://localhost:10101"

    async def fake_delegate(**kwargs) -> str:
        return "Specialist response"

    monkeypatch.setattr(app_module, "discover", fake_discover)
    monkeypatch.setattr(app_module, "delegate", fake_delegate)

    response = client.post(
        "/api/v1/queries",
        json={"question": "What are the contract and tax consequences?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "Specialist response"
    assert payload["latency_seconds"] >= 0
