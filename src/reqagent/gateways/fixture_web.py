"""The prototype's stand-in for the public web: the dataset's fixture pages (dataset/fixture_web/), answered under the
spec's own URLs, with no network. `search` ranks the pages by shared words; `fetch` returns a page by its URL. The tool
gateway still applies the allow-list, so the forum page (not allow-listed) is dropped as it would be on the real web."""
import json
from pathlib import Path

from reqagent.capabilities.web import FixtureSearch

ROOT = Path(__file__).resolve().parents[3]


def fixture_web(folder: Path = ROOT / "dataset" / "fixture_web") -> dict:
    index = json.loads((folder / "search.json").read_text())
    files = {r["url"]: folder / r["file"] for r in index["results"]}
    search = FixtureSearch([{"url": r["url"], "title": r["title"], "text": r["snippet"]} for r in index["results"]])

    def fetch(url: str, timeout: float = 20) -> tuple[int, str, bytes]:
        path = files.get(url)
        return (200, "text/html; charset=utf-8", path.read_bytes()) if path and path.exists() else (404, "text/plain", b"")

    return {"search": search, "fetch": fetch}
