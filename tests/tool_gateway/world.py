"""A tool gateway over the real mock ticket server, with real grants and the real Cedar check."""
import copy
import json
import sys
from pathlib import Path

from reqagent.agents.definitions import load_settings
from reqagent.gateways.tool_gateway import ToolGateway
from tests.capabilities.fakes import CONFIG

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = load_settings()
TICKETS = json.loads((ROOT / "mock_servers" / "tickets.json").read_text())


def connectors(**env):
    conn = copy.deepcopy(CONFIG.connectors)
    conn["ticket_system"]["command"] = [sys.executable, "mock_servers/tickets_mcp.py"]
    conn["ticket_system"]["env"] = {k: str(v) for k, v in env.items()}
    return conn


def gateway(permissions, *, timeout_s=20, retries=2, conn=None, pins=None, **env) -> ToolGateway:
    return ToolGateway(permissions=permissions, connectors=conn or connectors(**env), pins=pins or SETTINGS["tool_pins"],
                       timeout_s=timeout_s, retries=retries, backoff=[0.01, 0.02], calls_per_second=50,
                       allowed_domains=CONFIG.allow_lists["web_domains"])
