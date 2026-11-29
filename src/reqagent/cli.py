"""reqagent command line. Each sub-command is wired up by its plan task."""
import argparse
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
}


def _secrets(args):
    from getpass import getpass

    from reqagent.core.settings import set_secret

    if len(args.args) != 2 or args.args[0] != "set":
        print("usage: reqagent secrets set <name>", file=sys.stderr)
        return 2
    set_secret(args.args[1], getpass(f"{args.args[1]}: "))
    return 0


HANDLERS = {"secrets": _secrets}  # name -> callable(args); later tasks add theirs


def main(argv=None):
    parser = argparse.ArgumentParser(prog="reqagent")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in COMMANDS.items():
        sub.add_parser(name, help=help_text).add_argument("args", nargs="*")
    args = parser.parse_args(argv)
    handler = HANDLERS.get(args.command)
    if handler is None:
        print(f"{args.command}: not implemented yet", file=sys.stderr)
        return 2
    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
