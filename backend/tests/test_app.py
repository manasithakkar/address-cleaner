import os, tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
import httpx, pytest
from fastapi.testclient import TestClient
from app import services
from app.main import app
from app.normalizer import normalize

def down(*a, **k):
    raise httpx.ConnectError("offline")

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(httpx, "get", down)
    monkeypatch.setattr(httpx, "post", down)

@pytest.mark.parametrize("raw,expected", [
    ("123 main st apt 4", "123 Main Street, Unit 4"),
    ("45 n king rd #2", "45 North King Road, Unit 2"),
    ("4-10 north st", "10 North Street, Unit 4"),
    ("12 st george st", "12 St George Street"),
    ("100 queen st w", "100 Queen Street West")])
def test_rules(raw, expected):
    assert normalize(raw)["formatted_address"] == expected

def test_outages_fall_back():
    r = TestClient(app).post("/api/addresses/normalize", json={"address": "123 main st", "city": "Toronto", "method": "ai"})
    assert r.status_code == 201
    assert r.json()["method"] == "rules"
    assert r.json()["geocoding"]["status"] == "provider_unavailable"
    assert TestClient(app).get(f"/api/addresses/{r.json()['id']}").status_code == 200

def test_blank_rejected():
    assert TestClient(app).post("/api/addresses/normalize", json={"address": "  "}).status_code == 422

def test_batch_csv():
    client = TestClient(app)
    send = lambda column: client.post("/api/batches/clean", data={"column": column},
                                      files={"file": ("a.csv", b"id,address\n1,123 main st\n2,\n")})
    assert "123 Main Street" in send("address").text
    assert send("nope").status_code == 400
