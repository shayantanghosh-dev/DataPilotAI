# Run only in a fresh disposable checkout with HOSTED_UI=true and METADATA_BACKEND=sqlite.
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.config import settings

with TestClient(app) as client:
    auth = ("owner", settings.workspace_password.get_secret_value())
    assert client.get("/healthz").status_code == 200
    assert client.get("/").status_code == 401
    assert client.get("/api/v1/datasets", auth=("owner", "wrong")).status_code == 401
    assert client.get("/api/v1/datasets").status_code == 401
    assert client.get("/", auth=auth).status_code == 200
    data = client.get("/api/v1/datasets", auth=auth).json()
    assert len(data) == 1 and data[0]["row_count"] == 6, data
    ident = data[0]["id"]
    assert client.get(f"/api/v1/datasets/{ident}/preview", auth=auth).status_code == 200
    assert (
        client.post(
            "/api/v1/datasets/upload",
            auth=auth,
            files={"file": ("test.csv", b"a,b\n1,2\n")},
        ).status_code
        == 403
    )
    headers = {"X-DataPilot-Request": "1"}
    new = client.post(
        "/api/v1/datasets/upload",
        auth=auth,
        headers=headers,
        files={"file": ("test.csv", b"a,b\n1,2\n")},
    )
    assert new.status_code == 201, new.text
    assert (
        client.delete(
            f"/api/v1/datasets/{new.json()['id']}", auth=auth, headers=headers
        ).status_code
        == 200
    )
    ai = client.post(
        f"/api/v1/datasets/{ident}/ask",
        auth=auth,
        headers=headers,
        json={"question": "Total revenue?"},
    )
    assert ai.status_code == 503, ai.text
    assert (
        client.get("/api/v1/health", auth=auth).json()["databases"]["sqlite"]
        == "healthy"
    )
    print(
        "Hosted smoke checks passed: sample, auth, CSRF, upload, preview, deletion, health, and no-key AI response."
    )
