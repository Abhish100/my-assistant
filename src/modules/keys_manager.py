"""
keys_manager.py

Simple helper to load API keys from src/resources/keys.json or environment.
"""
from pathlib import Path
import json
import os
from typing import Dict, Optional

_KEYS_PATH = Path(__file__).resolve().parents[1] / "resources" / "keys.json"


def load_keys(path: Optional[str] = None) -> Dict[str, str]:
    p = Path(path) if path else _KEYS_PATH
    if not p.exists():
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                return {}
            return {k: str(v) for k, v in data.items()}
    except Exception:
        return {}


def get_key(name: str, path: Optional[str] = None) -> Optional[str]:
    # prefer env var
    v = os.environ.get(name)
    if v:
        return v
    keys = load_keys(path)
    val = keys.get(name)
    if val and ("your_" in val or val.startswith("sk-") is False and len(val) < 10):
        # warn if looks like placeholder (caller may log)
        return val
    return val


def warn_if_placeholders(path: Optional[str] = None) -> bool:
    keys = load_keys(path)
    for k, v in keys.items():
        if isinstance(v, str) and ("your_" in v or v.strip() == "" or v.startswith("REPLACE")):
            return True
    return False