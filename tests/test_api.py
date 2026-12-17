from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["indexed_chunks"] == 377


def test_ask_out_of_scope_abstains():
    resp = client.post(
        "/ask",
        json={
            "query": "Qual é a receita tradicional de pão de queijo mineiro?",
            "chat_history": [],
            "model_name": "gemini",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["abstained"] is True
    assert "não encontrei base nos documentos" in body["answer"].lower()
    assert body["sources"] == []


def test_ask_in_scope_returns_citation_and_sources():
    resp = client.post(
        "/ask",
        json={
            "query": "Quais são as responsabilidades do empregador quanto ao EPI na NR-06?",
            "chat_history": [],
            "model_name": "gemini",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["abstained"] is False
    assert "NR-06" in body["answer"]
    assert len(body["sources"]) > 0
    assert any(s["norma"] == "NR-06" for s in body["sources"])
