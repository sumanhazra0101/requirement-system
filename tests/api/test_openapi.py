"""Every route is typed, and the UI's committed copy of the schema is the one the app serves."""
import json
from pathlib import Path

from reqagent.api.app import create_app
from tests.api import fixture_case as fx

UI_SCHEMA = Path(__file__).resolve().parents[2] / "ui" / "src" / "api" / "openapi.json"
STREAMS_AND_FILES = {"/api/cases/{case_id}/events", "/api/cases/{case_id}/documents/{kind}/{version}/{fmt}"}


def test_every_route_has_request_and_response_models(pg):
    spec = create_app(fx.system(pg)).openapi()
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            if path in STREAMS_AND_FILES:
                continue
            schema = op["responses"]["200"]["content"]["application/json"]["schema"]
            assert schema not in ({}, {"type": "object"}) and "additionalProperties" not in schema, (method, path, schema)
            if method in ("post", "put"):
                assert "requestBody" in op, (method, path)


def test_openapi_generated_and_committed_types_up_to_date(pg):
    spec = create_app(fx.system(pg)).openapi()
    assert json.loads(UI_SCHEMA.read_text()) == spec, "run: npm --prefix ui run types"
