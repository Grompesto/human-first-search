from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_search_endpoint_ranking():
    response_lenient = client.post(
        "/api/v1/search",
        json={"query": "example", "ai_strictness": 0}
    )
    assert response_lenient.status_code == 200
    data_lenient = response_lenient.json()
    
    response_strict = client.post(
        "/api/v1/search",
        json={"query": "example", "ai_strictness": 100}
    )
    assert response_strict.status_code == 200
    data_strict = response_strict.json()

    assert "results" in data_lenient
    assert "results" in data_strict
    
    if len(data_lenient["results"]) > 0 and len(data_strict["results"]) > 0:
        score_lenient = data_lenient["results"][0]["final_score"]
        score_strict = data_strict["results"][0]["final_score"]
        assert score_strict <= score_lenient + 0.0001