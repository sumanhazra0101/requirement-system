"""Tool gateway, MCP client and the mock ticket server (plan Task 4.5; multi-agent-layer-spec.md §4.5 T3/T4)."""
import json
import sys
import time

import pytest

from reqagent.gateways.mcp_client import McpClient
from reqagent.gateways.tool_gateway import GatewayError, tool_hash
from tests.capabilities.fakes import CASE, make_ctx, make_services
from tests.tool_gateway.world import SETTINGS, connectors, gateway

LSV = ["role:task_runner", "role:case_reader", "role:feedback_reader", "role:live_system_reader", "role:model_user",
       "role:safety_check_user"]


@pytest.fixture
def world():
    services = make_services()
    ctx = make_ctx(services, roles=LSV)
    audit = []
    services.permissions.audit = audit.append
    made = []

    def gw(**kw):
        g = gateway(services.permissions, **kw)
        made.append(g)
        return g

    yield services, ctx, gw, audit
    for g in made:
        g.close()


def call(g, ctx, key="DLP-482", component="tool_gateway_call", account="crm-acc-00731", grant=None):
    return g.call("ticket_system.get_issue", {"key": key}, grant_id=ctx.grant.grant_id if grant is None else grant, component=component,
                  case_id=CASE, account_id=account)


def test_get_issue_returns_record(world):
    services, ctx, gw, audit = world
    raw = call(gw(), ctx)
    assert raw["key"] == "DLP-482" and raw["fields"]["summary"] == "Block file uploads containing source code to unsanctioned GenAI tools"
    entry = next(a for a in audit if a.checked_by == "tool_gateway")
    assert (entry.decision, entry.component, entry.resource, entry.target) == ("allowed", "tool_gateway_call",
                                                                               "live_system:ticket_system", "DLP-482")


def test_no_write_tool_exposed():
    client = McpClient([sys.executable, "mock_servers/tickets_mcp.py"])
    try:
        tools = client.list_tools()
    finally:
        client.close()
    assert {t["name"] for t in tools} == {"get_issue", "search_issues"}
    assert all(t["annotations"]["readOnlyHint"] and not t["annotations"]["destructiveHint"] for t in tools)
    assert {f"ticket_system.{t['name']}": tool_hash(t) for t in tools} == SETTINGS["tool_pins"]


def test_write_tool_never_called_even_if_the_server_offers_one(world):
    services, ctx, gw, _ = world
    conn = connectors(TICKETS_WRITE=1)
    g = gw(conn=conn)
    with pytest.raises(GatewayError) as e:
        g.call("ticket_system.update_issue", {"key": "DLP-482", "status": "Done"}, grant_id=ctx.grant.grant_id,
               component="tool_gateway_call", case_id=CASE, account_id="crm-acc-00731")
    assert "not on the allow-list" in e.value.detail
    conn["ticket_system"]["tools"].append("update_issue")  # even when someone allow-lists it, it isn't read-only
    g2 = gw(conn=conn, pins=SETTINGS["tool_pins"] | {"ticket_system.update_issue": "x"})
    with pytest.raises(GatewayError) as e:
        g2.call("ticket_system.update_issue", {"key": "DLP-482", "status": "Done"}, grant_id=ctx.grant.grant_id,
                component="tool_gateway_call", case_id=CASE, account_id="crm-acc-00731")
    assert "not a read-only tool" in e.value.detail


def test_changed_tool_definition_refused(world):
    services, ctx, gw, _ = world
    with pytest.raises(GatewayError) as e:
        call(gw(TICKETS_CHANGED=1), ctx)
    assert e.value.reason == "tool_error" and "not the pinned one" in e.value.detail


def test_timeout_then_retry_then_tool_unavailable(world):
    services, ctx, gw, _ = world
    g = gw(TICKETS_DELAY=1.5, timeout_s=0.3, retries=2)
    start = time.monotonic()
    with pytest.raises(GatewayError) as e:
        call(g, ctx)
    assert e.value.reason == "tool_unavailable" and "after 3 tries" in e.value.detail
    assert time.monotonic() - start < 10


def test_stopped_server_is_tool_unavailable(world):
    services, ctx, gw, _ = world
    conn = connectors()
    conn["ticket_system"]["command"] = [sys.executable, "mock_servers/no_such_server.py"]
    with pytest.raises(GatewayError) as e:
        call(gw(conn=conn), ctx)
    assert e.value.reason == "tool_unavailable"


def test_project_not_allowed_refused(world):
    services, ctx, gw, _ = world
    with pytest.raises(GatewayError) as e:
        call(gw(), ctx, key="FIN-12")
    assert "project FIN is not allowed" in e.value.detail
    with pytest.raises(GatewayError):
        call(gw(), ctx, account="crm-acc-00412")  # another account's projects


def test_call_without_grant_refused(world):
    services, ctx, gw, audit = world
    for grant, reason in (("", "no_grant"), ("grt-7f2c91", "no_grant")):
        with pytest.raises(GatewayError) as e:
            call(gw(), ctx, grant=grant)
        assert reason in e.value.detail
    assert audit[-1].decision == "refused" and audit[-1].checked_by == "tool_gateway"


def test_wrong_component_refused(world):
    services, ctx, gw, audit = world
    with pytest.raises(GatewayError) as e:
        call(gw(), ctx, component="snapshot")
    assert "wrong_component" in e.value.detail and audit[-1].reason == "wrong_component"


def test_grant_for_another_system_refused(world):
    services, _, gw, _ = world
    ctx = make_ctx(services, roles=LSV, live_systems=("crm",))
    with pytest.raises(GatewayError) as e:
        call(gw(), ctx)
    assert "does not name live_system:ticket_system" in e.value.detail


def test_off_list_domain_refused(world):
    services, _, gw, _ = world
    ctx = make_ctx(services, agent="external_research", roles=["role:task_runner", "role:web_reader"])
    g = gw()
    g.web["fetch"] = lambda url, timeout: (200, "text/html", b"<p>x</p>")
    with pytest.raises(GatewayError) as e:
        g.call("public_sources.fetch", {"url": "https://forum.random.example/t/1234"}, grant_id=ctx.grant.grant_id,
               component="fetcher", case_id=CASE)
    assert "not an allow-listed domain" in e.value.detail
    assert g.call("public_sources.fetch", {"url": "http://localhost:1/x"}, grant_id=ctx.grant.grant_id, component="fetcher",
                  case_id=CASE)[0] == 200


def test_rate_limit_waits(world):
    services, ctx, _, _ = world
    from reqagent.gateways.tool_gateway import ToolGateway

    slept = []
    g = ToolGateway(permissions=services.permissions, connectors=connectors(), pins=SETTINGS["tool_pins"], calls_per_second=2,
                    sleep=slept.append)
    try:
        call(g, ctx)
        g._wait_rate("ticket_system")
        g._wait_rate("ticket_system")
    finally:
        g.close()
    assert len(slept) >= 1 and 0.4 < slept[-1] <= 1.0
