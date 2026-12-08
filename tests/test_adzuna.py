from io import BytesIO
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient

from backend import adzuna
from backend.main import app


def configure_adzuna(monkeypatch):
    monkeypatch.setenv("ADZUNA_ENABLED", "true")
    monkeypatch.setenv("ADZUNA_APP_ID", "example-id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "example-key")
    adzuna.search_jobs.cache_clear()


def test_search_preserves_city_and_omits_unspecified_filters(monkeypatch):
    configure_adzuna(monkeypatch)

    def list_jobs(request, timeout):
        params = parse_qs(urlsplit(request.full_url).query)
        assert params["where"] == ["Chicago, Illinois"]
        assert "what" not in params
        assert timeout == 10
        return BytesIO(b'{"results":[{"title":"Software Engineer"}]}')

    monkeypatch.setattr(adzuna, "urlopen", list_jobs)
    response = TestClient(app).get("/api/jobs", params={"location": " Chicago, Illinois "})
    assert response.status_code == 200
    assert response.json()["source"] == "adzuna"
    assert response.json()["jobs"][0]["title"] == "Software Engineer"
    adzuna.search_jobs.cache_clear()


def test_rejected_credentials_return_public_error_without_leaking_key(monkeypatch):
    configure_adzuna(monkeypatch)

    def reject_request(request, timeout):
        raise HTTPError(request.full_url, 401, "unauthorized", {}, None)

    monkeypatch.setattr(adzuna, "urlopen", reject_request)
    response = TestClient(app).get("/api/jobs", params={"query": "Software Engineer"})
    assert response.status_code == 502
    assert "provider rejected the server credentials" in response.json()["detail"]
    assert "example-key" not in response.text
