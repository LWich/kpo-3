from urllib.parse import urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

from analysis_service.adapters import api as analysis
from analysis_service.adapters.sqlite import ReportRepository
from common.contracts import MAX_UPLOAD
from gateway.adapters import api as gateway
from store.adapters import api as store
from store.adapters.sqlite import ArtifactRepository


class ServiceRouter:
    def __init__(self, targets):
        self.targets = targets
        self.offline = set()

    async def request(self, method, url, **kwargs):
        target = urlsplit(url)
        if target.port in self.offline:
            raise httpx.ConnectError("offline")
        return self.targets[target.port].request(method, target.path, **kwargs)


@pytest.fixture
def system(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "repository", ArtifactRepository(tmp_path / "store.db"))
    monkeypatch.setattr(analysis, "repository", ReportRepository(tmp_path / "reports.db"))
    monkeypatch.setattr(gateway, "store_url", "http://127.0.0.1:8001")
    monkeypatch.setattr(gateway, "analysis_url", "http://127.0.0.1:8002")
    monkeypatch.setattr(analysis, "store_url", "http://127.0.0.1:8001")
    with (
        TestClient(store.app) as storage,
        TestClient(analysis.app) as builds,
        TestClient(gateway.app) as public,
    ):
        router = ServiceRouter({8001: storage, 8002: builds})
        analysis.app.state.client = router
        gateway.app.state.client = router
        yield public, router


def submit(client, content=b"print(1)", assignment_id="hw-3"):
    return client.post(
        "/submissions",
        data={"student": "Анна", "assignment_id": assignment_id},
        files={"file": ("main.py", content)},
    )


def test_submission_and_summary(system):
    client, _ = system
    response = submit(client)
    assert response.status_code == 201
    report = response.json()
    assert report["success"] is True
    submission_id = report["submission"]["id"]
    assert client.get(f"/submissions/{submission_id}/artifact").content == b"print(1)"
    assert client.get(f"/submissions/{submission_id}/report").json() == report
    assert submit(client, b"def").json()["status"] == "failed"
    assert submit(client, assignment_id="another").status_code == 201
    summary = client.get("/assignments/hw-3/reports").json()
    assert [summary[key] for key in ("total", "passed", "failed", "pending")] == [2, 1, 1, 0]
    assert client.get("/").status_code == 200
    assert "/submissions" in client.get("/openapi.json").json()["paths"]


def test_recover_saved_submission(system):
    client, router = system
    router.offline.add(8002)
    result = submit(client)
    assert result.status_code == 503
    submission_id = result.json()["detail"]["submission_id"]
    assert client.get(f"/submissions/{submission_id}/artifact").status_code == 200
    router.offline.clear()
    assert client.get("/assignments/hw-3/reports").json()["pending"] == 1
    assert client.get(f"/submissions/{submission_id}/report").status_code == 404
    first = client.post(f"/submissions/{submission_id}/analyze").json()
    assert first["success"]
    assert client.post(f"/submissions/{submission_id}/analyze").json() == first
    assert client.get("/assignments/hw-3/reports").json()["pending"] == 0


def test_store_unavailable(system):
    client, router = system
    router.offline.add(8001)
    result = submit(client)
    assert result.status_code == 503
    assert "Store" in result.json()["detail"]
    router.offline.clear()
    assert client.get("/assignments/hw-3/reports").json()["total"] == 0


def test_invalid_requests(system):
    client, _ = system
    assert submit(client, assignment_id="bad id").status_code == 422
    assert submit(client, b"x" * (MAX_UPLOAD + 1)).status_code == 413
    missing = "/submissions/00000000-0000-0000-0000-000000000000/artifact"
    assert client.get(missing).status_code == 404
