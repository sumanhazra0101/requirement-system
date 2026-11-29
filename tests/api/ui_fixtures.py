"""Write ui/src/test/api.json: the API's real responses for the fixture case, which the UI tests serve from a fake fetch.
Run: REQAGENT_TEST_DB=reqagent_test_api uv run python -m tests.api.ui_fixtures"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from tests.api import fixture_case as fx
from tests.api.serve_fixture import seeded_system
from reqagent.api.app import create_app

OUT = Path(__file__).resolve().parents[2] / "ui" / "src" / "test" / "api.json"
C = f"/api/cases/{fx.CASE}"
PATHS = ["/api/people", "/api/cases", "/api/knowledge", C, f"{C}/graph", f"{C}/metrics", f"{C}/documents", f"{C}/review", f"{C}/trace",
         f"{C}/steps?component=ingestion.adapter.text", f"{C}/documents/brd/1/md", f"{C}/documents/brd/1/json"]


def main():
    system = seeded_system()
    client = TestClient(create_app(system, jaeger=fx.Jaeger()))
    out = {}
    for person in ("u-rev-1", "u-sub-1"):
        client.post("/api/session", json={"person_id": person})
        out["/api/me" if person == "u-rev-1" else "me_submitter"] = client.get("/api/me").json()
        for p in PATHS:
            r = client.get(p)
            assert r.status_code == 200, (p, r.text)
            key = p if person == "u-rev-1" else f"{p} as submitter"
            out[key] = r.text if p.endswith("/md") else r.json()
    OUT.write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
