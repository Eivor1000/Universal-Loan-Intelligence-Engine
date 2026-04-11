"""
Loads sector benchmark data from the static Damodaran JSON file.
"""
import json
from pathlib import Path
from typing import Dict, Any

_BENCHMARK_PATH = Path(__file__).parent.parent / "data" / "benchmarks.json"

_cache: Dict[str, Any] = {}


def load_benchmarks() -> Dict[str, Any]:
    global _cache
    if _cache:
        return _cache
    if _BENCHMARK_PATH.exists():
        _cache = json.loads(_BENCHMARK_PATH.read_text(encoding="utf-8"))
    else:
        _cache = {}
    return _cache
