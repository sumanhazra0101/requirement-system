import subprocess
import sys
from pathlib import Path

from reqagent.cli import COMMANDS

ROOT = Path(__file__).resolve().parents[1]


def test_help_lists_commands():
    out = subprocess.run([sys.executable, "-m", "reqagent.cli", "--help"], capture_output=True, text=True, check=True).stdout
    for cmd in ("setup", "serve", "run", "review", "eval", "replay", "secrets", "clean", "traces", "conformance", "schemas"):
        assert cmd in COMMANDS
        assert cmd in out


def test_gitignore_excludes_secrets():
    lines = (ROOT / ".gitignore").read_text().splitlines()
    for entry in (".env", "var/", ".venv/", "venv/", "node_modules/"):
        assert entry in lines
