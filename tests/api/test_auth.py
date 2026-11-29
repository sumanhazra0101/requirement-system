"""Sign-in as a demo user, the session cookie, roles on every route, and the audit of every write."""
from tests.api import fixture_case as fx


def test_people_listed_for_the_sign_in_screen(client):
    people = client.get("/api/people").json()
    assert {"person_id": "u-rev-1", "name": "Ritu Sharma", "roles": ["requirement_owner"]} in people


def test_sign_in_sets_cookie(client):
    r = client.post("/api/session", json={"person_id": "u-rev-1"})
    cookie = r.headers["set-cookie"].lower()
    assert r.status_code == 200 and "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/api/me").json()["roles"] == ["requirement_owner"]


def test_unknown_person_refused(client):
    assert client.post("/api/session", json={"person_id": "u-nobody"}).status_code == 401


def test_tampered_cookie_refused(client):
    client.cookies.set("reqagent_session", "u-admin-1.0000")
    assert client.get("/api/me").status_code == 401


def test_routes_need_sign_in(client):
    for path in ("/api/me", "/api/cases", f"/api/cases/{fx.CASE}", f"/api/cases/{fx.CASE}/graph"):
        assert client.get(path).status_code == 401, path


def test_route_without_role_403(as_):
    assert as_("u-sub-1").post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "approved"}).status_code == 403
    assert as_("u-rev-1").post("/api/packages", data={"form": "{}"}, files={"files": ("a.txt", b"x")}).status_code == 403


def test_sign_out(as_):
    c = as_("u-rev-1")
    assert c.delete("/api/session").status_code == 200
    assert c.get("/api/me").status_code == 401


def test_audit_on_write(as_, system):
    as_("u-rev-1").post(f"/api/reviews/{fx.REVIEW}/decision", json={"decision": "approved"})
    with system.pool.connection() as conn:
        rows = conn.execute("SELECT person_id, action, target FROM app.api_audit ORDER BY audit_id").fetchall()
    assert ("u-rev-1", "session.create", "u-rev-1") in rows
    assert ("u-rev-1", "review.decide", fx.REVIEW) in rows
