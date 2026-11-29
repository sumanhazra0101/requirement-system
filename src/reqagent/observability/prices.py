"""Model prices and the cost of a model call. A plan addition: the specs ask for usage against budgets, not money
(see config/model_prices.yaml)."""
from pathlib import Path

import yaml

PRICES_FILE = Path(__file__).resolve().parents[3] / "config" / "model_prices.yaml"


def load_prices(path: Path = PRICES_FILE) -> dict:
    return yaml.safe_load(path.read_text())["models"]


def cost(prices: dict, model: str | None, tokens_in: int, tokens_out: int) -> tuple[float | None, float | None]:
    """(actual, list) in USD. A free-tier or local model costs nothing, but its list price is still given.
    (None, None) for a model with no price."""
    p = prices.get(model) if model else None
    if p is None:
        return None, None
    listed = (tokens_in * p["input"] + tokens_out * p["output"]) / 1_000_000
    return (0.0 if p["tier"] in ("free", "local") else listed), listed
