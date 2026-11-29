"""reqagent command line. Each sub-command is wired up by its plan task."""
import argparse
import json
import sys

COMMANDS = {
    "setup": "start-up checks, migrations, seed past data",
    "serve": "backend, mock ticket system, fixture web",
    "run": "run a package folder end to end",
    "review": "act as a reviewer on a case",
    "eval": "run eval suites",
    "replay": "re-run a case from recordings",
    "secrets": "store secrets in the macOS Keychain",
    "clean": "remove generated state",
    "traces": "open the case trace in Jaeger",
    "conformance": "check the orchestrator against the master architecture",
    "schemas": "check schemas against the spec examples",
    "metrics": "latency, model usage, tool calls, cost and failures per step of a case",
    "knowledge": "index, list or delete knowledge base documents",
    "outputs": "save cases' outputs under outputs/<case_id>/ (every case, or those named)",
}


def _secrets(args):
    from getpass import getpass

    from reqagent.core.settings import set_secret

    if len(args.args) != 2 or args.args[0] != "set":
        print("usage: reqagent secrets set <name>", file=sys.stderr)
        return 2
    set_secret(args.args[1], getpass(f"{args.args[1]}: "))
    return 0


def _schemas(args):
    from reqagent.core import schema_registry as reg

    if args.args[:1] == ["--export"]:
        reg.load_all()
        reg.export(reg.ROOT / "schemas" / "json")
        print(f"exported {len(reg.REGISTRY)} schemas to schemas/json/")
        return 0
    if args.args[:1] != ["--check"]:
        print("usage: reqagent schemas --check [spec file ...] | --export", file=sys.stderr)
        return 2
    failed = False
    for spec in args.args[1:] or reg.SPEC_FILES:
        r = reg.check(spec)
        total = r.claimed + r.skipped + len(r.unclaimed) + len(r.invalid)
        print(f"{spec}: {r.claimed + r.skipped}/{total} claimed and valid ({r.skipped} skipped)")
        for line in r.unclaimed + r.invalid:
            print(f"  {line}")
        failed |= bool(r.unclaimed or r.invalid)
    return 1 if failed else 0


def _conformance(args):
    """Run the conformance scenarios with every layer configuration built so far, then show the flow-check report."""
    import os
    import subprocess
    from pathlib import Path

    if args.args[:1] != ["--report"]:
        print("usage: reqagent conformance --report [--real ingestion,context,agents,consolidation]", file=sys.stderr)
        return 2
    stitch = {"ingestion": "s1", "context": "s2", "agents": "s3", "consolidation": "s4", "publishing": "s5"}
    real = args.args[args.args.index("--real") + 1].split(",") if "--real" in args.args else list(stitch)
    files = [f"tests/conformance/test_stitch_{stitch[r]}.py" for r in real if Path(f"tests/conformance/test_stitch_{stitch[r]}.py").exists()]
    out = Path("var/flow-check/latest.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    env = os.environ | {"REQAGENT_FLOW_OUT": str(out.resolve()), "REQAGENT_TEST_DB": os.environ.get("REQAGENT_TEST_DB", "reqagent_test_flows")}
    code = subprocess.call([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not live and not slow",
                            "tests/flows", "tests/conformance/test_ports.py", *files], env=env)
    report = out.with_suffix(".md")
    if report.exists():
        print(report.read_text())
        print(f"report: {report}")
    return code


def _metrics(args):
    """reqagent metrics <case_id> [--run RUN] [--json]. Tokens and cost come from the case trace in Jaeger, if it is up."""
    import json

    import httpx

    from reqagent.core.settings import Settings
    from reqagent.observability import metrics
    from reqagent.observability.jaeger_read import JaegerRead
    from reqagent.stores import db, records

    a = args.args
    if not a or a[0].startswith("-") or ("--run" in a and a.index("--run") + 1 >= len(a)):
        print("usage: reqagent metrics <case_id> [--run RUN] [--json]", file=sys.stderr)
        return 2
    settings = Settings()
    pool = db.open_pool(settings.database_url, size=1)
    try:
        case = records.get_case(pool, a[0])
        if case is None:
            print(f"no case {a[0]}", file=sys.stderr)
            return 1
        try:
            spans = JaegerRead(settings.jaeger_url, timeout=3).trace(case["trace_id"]) or None
        except httpx.HTTPError:
            spans = None
        report = metrics.case_metrics(pool, a[0], run_id=a[a.index("--run") + 1] if "--run" in a else None, spans=spans)
    finally:
        pool.close()
    print(json.dumps(report, default=str, indent=1) if "--json" in a else metrics.table(report))
    return 0


def _serve(args):
    """reqagent serve [--port 8000]: the backend API (and, through the composition root, every layer) on localhost."""
    import uvicorn

    from reqagent.api.app import create_app

    port = int(args.args[args.args.index("--port") + 1]) if "--port" in args.args else 8000
    uvicorn.run(create_app(), host="127.0.0.1", port=port)
    return 0


def _knowledge(args):
    from reqagent.knowledge.jobs import cli

    return cli(args.args)


def _run(args):
    """reqagent run <package folder> [--reviews <decision file or folder>] [--out outputs]"""
    from pathlib import Path

    from reqagent import system as sysmod
    from reqagent.outputs import write_outputs

    if not args.args:
        print("usage: reqagent run <package folder> [--reviews <file or folder>] [--out outputs]", file=sys.stderr)
        return 2
    opt = dict(zip(args.args[1::2], args.args[2::2]))
    folder = Path(args.args[0])
    system = sysmod.build_system()
    try:
        case_id = sysmod.run_package(system, folder, reviews=opt.get("--reviews"))
        out = write_outputs(system, case_id, opt.get("--out", "outputs"),
                            inputs={"package": str(folder), "reviews": opt.get("--reviews"),
                                    "model": "mock" if system.settings.mock_model else "live"})
        from reqagent.stack import record_output_eval

        scored = record_output_eval(system.pool, case_id, out.parent)  # a case with an answer key is scored against it
    finally:
        system.close()
    print((out / "README.md").read_text())
    for r in scored:
        print(f"answer key: {r['result']} " + ", ".join(f"{k} {c['found']}/{c['expected']}" for k, c in r["scores"]["categories"].items()))
    print(f"outputs: {out}")
    return 0


def _outputs(args) -> int:
    """reqagent outputs [case_id ...]: the same folder `make run` writes, for cases already run (from the UI, say)."""
    from reqagent import system as sysmod
    from reqagent.outputs import write_outputs
    from reqagent.stack import record_output_eval

    system = sysmod.build_system()
    try:
        with system.pool.connection() as conn:
            cases = args.args or [r[0] for r in conn.execute("SELECT case_id FROM app.cases ORDER BY created_at")]
        for case_id in cases:
            out = write_outputs(system, case_id, system.settings.outputs_dir, inputs={"source": "reqagent outputs"})
            record_output_eval(system.pool, case_id, system.settings.outputs_dir)
            print(f"outputs: {out}")
    finally:
        system.close()
    return 0


HANDLERS = {"run": _run, "secrets": _secrets, "schemas": _schemas, "conformance": _conformance, "metrics": _metrics, "knowledge": _knowledge,
            "serve": _serve, "outputs": _outputs}  # name -> callable(args); later tasks add theirs


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(prog="reqagent")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in COMMANDS.items():
        sub.add_parser(name, help=help_text)
    if not argv or argv[0] not in COMMANDS:
        parser.parse_args(argv)  # prints help or the error
        return 2
    args = argparse.Namespace(command=argv[0], args=argv[1:])  # each handler reads its own arguments
    handler = HANDLERS.get(args.command)
    if handler is None:
        print(f"{args.command}: not implemented yet", file=sys.stderr)
        return 2
    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
