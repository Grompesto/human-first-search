from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_search_endpoint_ranking():
    response_lenient = client.post(
        "/api/v1/search",
        json={"query": "python", "ai_strictness": 0}
    )
    assert response_lenient.status_code == 200
    data_lenient = response_lenient.json()
    
    response_strict = client.post(
        "/api/v1/search",
        json={"query": "python", "ai_strictness": 100}
    )
    assert response_strict.status_code == 200
    data_strict = response_strict.json()

    top_doc_lenient = data_lenient["results"][0]["id"]
    top_doc_strict = data_strict["results"][0]["id"]
    
    assert top_doc_strict == "doc_1"