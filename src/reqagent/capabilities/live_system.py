"""Live system call T1-T7: read one record from a live system, read-only, through the tool gateway
(multi-agent-layer-spec.md §4.5; plan Task 8.5).

T1 tool_resolver: the entity ID's pattern names the system and its read tool (configuration); no match is
   record_not_found, without any call.  T2 argument_builder: arguments from the copied value only.
T3 tool_gateway_call and T4 connector: the tool gateway and its MCP client.  T5 normaliser: one record format, only the
fields allowed.  T6 content_check: the Guardrails Service on every text field; a field that fails is withheld; when
every field fails, guardrail_blocked.  T7 snapshot: the record with its read time, for this task."""
import re

from reqagent.capabilities.base import Capability, CapabilityFailed, Ctx
from reqagent.capabilities.schemas import (ConnectorExchange, ContentCheck, LiveReadInput, LiveReadOutput, LiveRecord, Normalised,
                                           ToolArgs, ToolResolution)
from reqagent.core import ids
from reqagent.core.enums import ReasonCode
from reqagent.gateways.tool_gateway import GatewayError, NotPermitted

WITHHELD = "[withheld: failed content check]"


def failed_checks(guardrails, text: str) -> list[str]:
    """Which content checks a text fails: text aimed at the AI, a jailbreak, a malicious payload."""
    found = guardrails.check_content(text or "")
    return [k for k in ("injection", "jailbreak", "malicious_payload") if found.get(k)]


def tool_resolver(entity_id: str, systems: dict) -> ToolResolution | None:
    for system, cfg in systems.items():
        for pattern in cfg["patterns"]:
            if re.fullmatch(pattern, entity_id):
                return ToolResolution(system=system, tool=f"{system}.{cfg['read_tool']}", pattern=pattern)
    return None


def normaliser(raw: dict, entity_id: str, system: str, cfg: dict) -> Normalised:
    fields = raw.get("fields", {})
    out: dict = {}
    for source, target in cfg["field_map"].items():
        name, _, sub = source.partition(".")
        value = fields.get(name.removesuffix("[]"))
        if value is None:
            continue
        if name.endswith("[]"):
            value = [v.get(sub) if isinstance(v, dict) else v for v in value]
        elif sub:
            value = value.get(sub) if isinstance(value, dict) else value
        if target in cfg["fields_allowed"] or name.removesuffix("[]") in cfg["fields_allowed"]:  # nothing else is kept
            out[target] = value
    when = out.pop("last_changed_at", None)
    if isinstance(when, str):
        when = re.sub(r"\.\d+\+0000$", "Z", when)
    rec = LiveRecord(entity_id=entity_id, system=system, title=out.pop("title", ""), status=out.pop("status", ""),
                     links=out.pop("links", []), last_changed_at=when, fields=out)
    return Normalised(record=rec)


class LiveSystemRead(Capability):
    """live_system.read: one record, read-only (§4.5)."""
    call_name = "live_system.read"
    capability = "live_system_call"
    input_model = LiveReadInput
    output_model = LiveReadOutput
    spend = "tool_call"
    binding = {"tool_resolver": ("read", "agent_directory"), "argument_builder": None,
               "tool_gateway_call": ("call", "live_system"), "connector": ("call", "live_system"), "normaliser": None,
               "content_check": ("call", "guardrails"), "snapshot": ("write", "snapshots")}

    def run(self, inputs: LiveReadInput, ctx: Ctx):
        systems = ctx.services.settings.get("live_systems", {})
        eid = inputs.entity_id
        not_found = {"record": None, "search_record": {"tool": self.call_name, "query": eid, "results": 0}}

        def resolve():
            ctx.require("read", "agent_directory", "tool_resolver", target="live system patterns")
            return tool_resolver(eid, systems) or {"record_not_found": eid}

        res = ctx.run_component("live_system.tool_resolver", resolve, inputs)
        if isinstance(res, dict):
            return not_found
        cfg = systems[res.system]
        args = ctx.run_component("live_system.argument_builder", lambda: ToolArgs(
            tool=res.tool, arguments={"key": eid, "fields": cfg["fields_allowed"]}), res)  # copied values only, never model text
        if ctx.services.tools is None:
            raise CapabilityFailed(ReasonCode.tool_unavailable, "no tool gateway")

        def call():
            try:
                raw = ctx.services.tools.call(res.tool, {"key": eid}, grant_id=ctx.grant.grant_id, component="tool_gateway_call",
                                              case_id=ctx.case_id, account_id=ctx.account_id)
            except NotPermitted as e:  # the account may not see this project: answered, with the reason
                return ConnectorExchange(request={"method": "tools/call"}, response={"error": "not_permitted", "detail": e.detail})
            except GatewayError as e:
                raise CapabilityFailed(e.reason, e.detail) from None
            return ConnectorExchange(request={"method": "tools/call", "params": {"name": res.tool.split(".", 1)[1],
                                                                                  "arguments": {"key": eid}}}, response=raw)

        exchange = ctx.run_component("live_system.tool_gateway_call", call, args)
        ctx.record("live_system.connector", exchange.request, exchange.response)
        if exchange.response.get("error") == "not_permitted":
            return not_found | {"not_permitted": exchange.response["detail"]}
        if exchange.response.get("error") == "not_found":
            return not_found  # a record that doesn't exist is an answer, not a failure (§6.2)
        norm = ctx.run_component("live_system.normaliser", lambda: normaliser(exchange.response, eid, res.system, cfg), exchange)

        def content_check():
            ctx.require("call", "guardrails", "content_check", target=eid)
            rec = norm.record
            texts = {"title": rec.title, "status": rec.status} | {k: v for k, v in rec.fields.items() if isinstance(v, str)}
            findings = [{"field": f, "check": c} for f, t in texts.items() for c in failed_checks(ctx.services.guardrails, t)]
            return ContentCheck(verdict="fail" if findings else "pass", findings=findings), texts

        check, texts = ctx.run_component("live_system.content_check", content_check, norm)
        record = norm.record.model_dump(mode="json")
        failed = {f.field for f in check.findings}
        if failed and failed >= set(texts):
            raise CapabilityFailed(ReasonCode.guardrail_blocked, f"every text field of {eid} failed the content check")
        for f in failed:
            if f in ("title", "status"):
                record[f] = WITHHELD
            else:
                record["fields"][f] = WITHHELD
        read_at = ctx.now.replace(microsecond=0)
        key = ctx.new_key(ids.snapshot_key(ctx.case_id, f"{ctx.task_id}/{eid}", read_at))  # this task's own, written once
        ctx.run_component("live_system.snapshot", lambda: ctx.put(key, {"record": record, "read_at": read_at.isoformat(),
                                                                         "task_id": ctx.task_id}, "snapshot"),
                          {"entity_id": eid})
        return {"record": record, "snapshot_key": key, "read_at": read_at, "content_check": check.verdict,
                "search_record": {"tool": self.call_name, "query": eid, "results": 1}}
