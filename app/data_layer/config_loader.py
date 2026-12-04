"""Single-source YAML configuration loader for CommuteSync."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = BASE_DIR / "config.yaml"

load_dotenv(BASE_DIR / ".env")


@lru_cache(maxsize=1)
def get_config() -> dict[str, Any]:
    """Load and cache config.yaml from repository root."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def reload_config() -> dict[str, Any]:
    """Clear cached config and reload from disk."""
    get_config.cache_clear()
    return get_config()
