"""Append-only JSONL trace and cost log helpers.

The log records supplied run metadata only. It does not guess token prices and
does not make network calls.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

REQUIRED_FIELDS = ("role", "check", "sources", "runtime_ms")
OPTIONAL_FIELDS = (
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "model",
    "provider",
    "estimated_cost",
    "currency",
    "cost_source",
    "timestamp",
    "note",
    "status",
)
ALLOWED_FIELDS = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS)
RATE_PAIRS = (
    ("prompt_per_1k", "completion_per_1k", 1_000.0),
    ("input_per_1k", "output_per_1k", 1_000.0),
    ("prompt_per_1m", "completion_per_1m", 1_000_000.0),
    ("input_per_1m", "output_per_1m", 1_000_000.0),
)


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_non_negative_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _is_token_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def validate_trace_entry(entry: Any) -> list[str]:
    """Return validation errors for one trace log entry."""
    if not isinstance(entry, dict):
        return ["trace entry must be a JSON object"]
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        if field not in entry:
            errors.append(f"trace entry missing key: {field}")
    for field in sorted(set(entry) - ALLOWED_FIELDS):
        errors.append(f"trace entry has unknown key: {field}")
    if not _is_nonempty_str(entry.get("role")):
        errors.append("trace entry role must be a non-empty string")
    if not _is_nonempty_str(entry.get("check")):
        errors.append("trace entry check must be a non-empty string")
    sources = entry.get("sources")
    if not isinstance(sources, list):
        errors.append("trace entry sources must be a list")
    else:
        for index, source in enumerate(sources):
            if not _is_nonempty_str(source):
                errors.append(f"trace entry sources[{index}] must be a non-empty string")
    runtime_ms = entry.get("runtime_ms")
    if not _is_non_negative_number(runtime_ms):
        errors.append("trace entry runtime_ms must be a non-negative finite number")
    for field in ("prompt_tokens", "completion_tokens", "total_tokens"):
        if field in entry and entry[field] is not None and not _is_token_count(entry[field]):
            errors.append(f"trace entry {field} must be a non-negative integer")
    if "estimated_cost" in entry and entry["estimated_cost"] is not None and not _is_non_negative_number(entry["estimated_cost"]):
        errors.append("trace entry estimated_cost must be a non-negative finite number or null")
    for field in ("model", "provider", "currency", "cost_source", "timestamp", "note", "status"):
        if field in entry and entry[field] is not None and not isinstance(entry[field], str):
            errors.append(f"trace entry {field} must be a string or null")
    return errors


def append_trace(path: str | Path, entry: Any) -> dict[str, Any]:
    """Validate one trace entry and append it as one JSONL line."""
    errors = validate_trace_entry(entry)
    if errors:
        raise ValueError("invalid trace entry: " + "; ".join(errors))
    saved = dict(entry)
    try:
        line = json.dumps(saved, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"trace entry is not finite JSON: {exc}") from exc
    output = Path(path)
    if output.exists() and not output.is_file():
        raise ValueError(f"trace path is not a file: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(line + "\n")
    return saved


def read_trace(path: str | Path) -> list[dict[str, Any]]:
    """Read a JSONL trace log. Empty lines are skipped."""
    entries: list[dict[str, Any]] = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid trace JSON on line {number}: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"trace line {number} is not a JSON object")
        entries.append(data)
    return entries


def _extract_rates(rates: Any, model: str) -> dict[str, Any] | None:
    if not isinstance(rates, dict):
        return None
    if isinstance(rates.get(model), dict):
        model_rates = rates[model]
        if any(pair[0] in model_rates or pair[1] in model_rates for pair in RATE_PAIRS):
            return model_rates
    if any(pair[0] in rates or pair[1] in rates for pair in RATE_PAIRS):
        return rates
    return None


def estimate_cost(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    rates: dict[str, Any] | None = None,
) -> float | None:
    """Estimate cost from caller-supplied rates. Returns None when rates are unavailable.

    Accepted rate pairs per 1,000 tokens: (prompt_per_1k, completion_per_1k) or
    (input_per_1k, output_per_1k). Per 1,000,000 token pairs are also accepted:
    (prompt_per_1m, completion_per_1m) or (input_per_1m, output_per_1m).
    Rates may be supplied directly or keyed by model name. No prices are built in.
    """
    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string")
    if not _is_token_count(prompt_tokens):
        raise ValueError("prompt_tokens must be a non-negative integer")
    if not _is_token_count(completion_tokens):
        raise ValueError("completion_tokens must be a non-negative integer")
    if rates is None:
        return None
    if not isinstance(rates, dict):
        raise ValueError("rates must be an object or null")
    selected = _extract_rates(rates, model.strip())
    if selected is None:
        return None
    for prompt_key, completion_key, divisor in RATE_PAIRS:
        if prompt_key in selected or completion_key in selected:
            if prompt_key not in selected or completion_key not in selected:
                return None
            prompt_rate = selected[prompt_key]
            completion_rate = selected[completion_key]
            if not _is_non_negative_number(prompt_rate) or not _is_non_negative_number(completion_rate):
                raise ValueError("rates must be non-negative finite numbers")
            cost = (prompt_tokens / divisor) * float(prompt_rate) + (completion_tokens / divisor) * float(completion_rate)
            return round(cost, 10)
    return None


class TraceLogger:
    """Convenience append-only trace logger."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def record(self, role: str, check: str, sources: list[str], runtime_ms: float, **fields: Any) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "role": role,
            "check": check,
            "sources": list(sources) if isinstance(sources, list) else sources,
            "runtime_ms": runtime_ms,
        }
        for key, value in fields.items():
            if value is not None:
                entry[key] = value
        return append_trace(self.path, entry)

    append = record
