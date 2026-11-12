from fastapi.testclient import TestClient
from app.main import app

client = TestClient(
    app,
)

response = client.get("/")
def test_root_endpoint():
    assert response.status_code == 200
    assert response.json()["message"] == "Human-first Search API"

def test_search_endpoint():
    client.post("/api/search")
    