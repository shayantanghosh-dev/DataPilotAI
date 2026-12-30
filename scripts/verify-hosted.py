# Run only against a fresh disposable hosted SQLite and DuckDB directory.
from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.main import app

headers = {"X-DataPilot-Request": "1"}
password = settings.workspace_password.get_secret_value()
with TestClient(app, base_url="https://testserver") as owner:
    health = owner.get("/healthz")
    assert health.status_code == 200 and health.headers.get("x-request-id")
    assert owner.get("/").status_code == 200
    assert owner.get("/api/v1/datasets").status_code == 401
    invalid = owner.post("/api/v1/auth/login", headers=headers, json={"username": "owner", "password": "sensitive-test-marker" * 12})
    assert invalid.status_code == 422 and "sensitive-test-marker" not in invalid.text
    assert invalid.headers.get("x-request-id") and invalid.headers.get("cache-control") == "no-store"
    assert owner.post("/api/v1/auth/login", json={"username": "owner", "password": password}).status_code == 403
    assert owner.post("/api/v1/auth/login", headers=headers, json={"username": "owner", "password": "wrong"}).status_code == 401
    assert owner.post("/api/v1/auth/login", headers=headers, json={"username": "owner", "password": password}).status_code == 200
    orig = owner.get("/api/v1/datasets").json()[0]
    assert orig["row_count"] == 6
    with TestClient(app, base_url="https://testserver") as guest, TestClient(app, base_url="https://testserver") as other:
        assert guest.post("/api/v1/auth/signup", headers=headers, json={"username": "tester", "password": "this-is-a-demo-only-password"}).status_code == 201
        assert other.post("/api/v1/auth/demo", headers=headers).status_code == 201
        dataset = guest.get("/api/v1/datasets").json()[0]
        ident = dataset["id"]
        for method, route in [("get", ""), ("get", "/preview"), ("get", "/history"), ("get", "/conversations"), ("get", "/reports"), ("delete", "")]:
            assert getattr(other, method)(f"/api/v1/datasets/{ident}{route}", headers=headers).status_code == 404
        assert guest.get(f"/api/v1/datasets/{orig['id']}/preview").status_code == 404
        assert owner.get(f"/api/v1/datasets/{ident}/preview").status_code == 404
        r = guest.post(f"/api/v1/datasets/{ident}/analyze", headers=headers, json={"operation": "group_sum", "category": "region", "measure": "revenue"})
        assert r.status_code == 200, r.text
        assert r.json()["rows"][0]["total"] == 130000
        cid = r.json()["conversation_id"]
        assert other.get(f"/api/v1/datasets/{ident}/conversations/{cid}").status_code == 404
        r = guest.post(f"/api/v1/datasets/{ident}/reports", headers=headers)
        assert r.status_code == 200, r.text
        rid = r.json()["id"]
        assert guest.get(f"/api/v1/datasets/{ident}/reports/{rid}").content.startswith(b"%PDF")
        assert other.get(f"/api/v1/datasets/{ident}/reports/{rid}").status_code == 404
        assert guest.post(f"/api/v1/datasets/{ident}/ask", headers=headers, json={"question": "Total revenue?"}).status_code == 403
        new = guest.post("/api/v1/datasets/upload", headers=headers, files={"file": ("test.csv", b"a,b\n1,2\n")})
        assert new.status_code == 201, new.text
        assert guest.delete(f"/api/v1/datasets/{new.json()['id']}", headers=headers).status_code == 200
        assert guest.post("/api/v1/auth/logout", headers=headers).status_code == 200
        assert guest.get("/api/v1/datasets").status_code == 401
        assert guest.post("/api/v1/auth/login", headers=headers, json={"username":"tester","password":"this-is-a-demo-only-password"}).status_code == 200
        assert guest.get("/api/v1/datasets").json()[0]["id"] == ident
    print("PASS: public entry, login, signup, guest, CSRF, isolation, analytics, PDF, upload, delete, logout and re-login")

# Exercise a bounded general limit without touching any data.
with TestClient(app, base_url="https://testserver") as limited:
    for _ in range(181):
        last = limited.get("/api/v1/auth/me")
    assert last.status_code == 429 and last.headers["Retry-After"] == "60"
    assert limited.get("/healthz").status_code == 200
print("PASS: request correlation, redacted validation and API throttling")
