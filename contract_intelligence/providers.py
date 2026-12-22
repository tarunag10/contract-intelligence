"""Offline-default provider configuration for role model selection.

The configuration stores environment variable names only. It never stores or
returns secret values. Live provider resolution still requires an explicit
approval flag, a model, a call cap and a named environment variable. Loading
or resolving a configuration makes no network call.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .validation import ROLES, load_json_strict

SCHEMA_PATH = Path(__file__).resolve().parent / "reference" / "schemas" / "provider-config.schema.json"
MODES = ("offline", "openai", "anthropic", "gemini")
LIVE_MODES = ("openai", "anthropic", "gemini")
TOP_LEVEL_KEYS = {"schema_version", "mode", "approval", "providers", "roles"}
APPROVAL_KEYS = {"live_calls_approved", "max_calls"}
PROVIDER_KEYS = {"model", "api_key_env", "base_url"}
ROLE_CONFIG_KEYS = {"provider", "model", "max_output_tokens"}
ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
BASE_URL_RE = re.compile(r"^https?://[^\s@]+$")

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
}


def default_provider_config() -> dict[str, Any]:
    """Return a fresh offline-default configuration."""
    return {
        "schema_version": 1,
        "mode": "offline",
        "approval": {"live_calls_approved": False, "max_calls": None},
        "providers": {},
        "roles": {},
    }


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def validate_provider_config(data: Any) -> list[str]:
    """Validate a provider configuration object or raw JSON text.

    Raw JSON text is parsed with strict duplicate-key and non-finite checks.
    """
    if isinstance(data, str):
        try:
            data = load_json_strict(data)
        except ValueError as exc:
            return [f"invalid JSON: {exc}"]
    if not isinstance(data, dict):
        return ["provider config must be a JSON object"]

    errors: list[str] = []
    keys = set(data.keys())
    for key in sorted(TOP_LEVEL_KEYS - keys):
        if key in ("schema_version", "mode"):
            errors.append(f"provider config missing key: {key}")
    for key in sorted(keys - TOP_LEVEL_KEYS):
        errors.append(f"provider config has unknown key: {key}")

    version = data.get("schema_version")
    if version != 1 or isinstance(version, bool):
        errors.append("provider config schema_version must be 1")
    mode = data.get("mode")
    if mode not in MODES:
        errors.append(f"provider config mode must be one of: {', '.join(MODES)}")

    approval = data.get("approval")
    approved = False
    max_calls = None
    if approval is not None:
        if not isinstance(approval, dict):
            errors.append("provider config approval must be an object")
        else:
            akeys = set(approval.keys())
            for key in sorted(akeys - APPROVAL_KEYS):
                errors.append(f"approval has unknown key: {key}")
            live_approved = approval.get("live_calls_approved")
            if not isinstance(live_approved, bool):
                errors.append("approval.live_calls_approved must be a boolean")
            else:
                approved = live_approved
            raw_max = approval.get("max_calls")
            if raw_max is not None:
                if not _positive_int(raw_max):
                    errors.append("approval.max_calls must be a positive integer or null")
                else:
                    max_calls = raw_max
    else:
        raw_max = None

    providers = data.get("providers")
    if providers is not None and not isinstance(providers, dict):
        errors.append("provider config providers must be an object")
        providers = {}
    elif providers is None:
        providers = {}
    if isinstance(providers, dict):
        for name, cfg in providers.items():
            ctx = f"providers.{name}"
            if name not in LIVE_MODES:
                errors.append(f"{ctx} is not a supported live provider")
                continue
            if not isinstance(cfg, dict):
                errors.append(f"{ctx} must be an object")
                continue
            ckeys = set(cfg.keys())
            for key in sorted(ckeys - PROVIDER_KEYS - {"api_key"}):
                errors.append(f"{ctx} has unknown key: {key}")
            if not _nonempty_str(cfg.get("model")):
                errors.append(f"{ctx}.model must be a non-empty string")
            env_name = cfg.get("api_key_env")
            if not isinstance(env_name, str) or not ENV_NAME_RE.fullmatch(env_name):
                errors.append(
                    f"{ctx}.api_key_env must be an uppercase environment variable name (for example OPENAI_API_KEY), not a secret value"
                )
            if "base_url" in cfg:
                base_url = cfg.get("base_url")
                if not isinstance(base_url, str) or not BASE_URL_RE.fullmatch(base_url):
                    errors.append(f"{ctx}.base_url must be an http(s) URL without credentials")
            if "api_key" in ckeys:
                errors.append(f"{ctx} must not store api_key; use api_key_env")

    roles = data.get("roles")
    if roles is not None and not isinstance(roles, dict):
        errors.append("provider config roles must be an object")
        roles = {}
    elif roles is None:
        roles = {}
    if isinstance(roles, dict):
        for role, cfg in roles.items():
            ctx = f"roles.{role}"
            if role not in ROLES:
                errors.append(f"{ctx} is not a known role")
            if not isinstance(cfg, dict):
                errors.append(f"{ctx} must be an object")
                continue
            rkeys = set(cfg.keys())
            for key in sorted(rkeys - ROLE_CONFIG_KEYS - {"api_key"}):
                errors.append(f"{ctx} has unknown key: {key}")
            if "api_key" in rkeys:
                errors.append(f"{ctx} must not store api_key; use api_key_env on the provider configuration")
            provider = cfg.get("provider")
            if provider not in MODES:
                errors.append(f"{ctx}.provider must be one of: {', '.join(MODES)}")
            if not _nonempty_str(cfg.get("model")):
                errors.append(f"{ctx}.model must be a non-empty string")
            if "max_output_tokens" in cfg and not _positive_int(cfg.get("max_output_tokens")):
                errors.append(f"{ctx}.max_output_tokens must be a positive integer")
            if provider in LIVE_MODES:
                pcfg = providers.get(provider) if isinstance(providers, dict) else None
                if not isinstance(pcfg, dict):
                    errors.append(f"{ctx} uses live provider {provider} without a provider configuration")
                elif not _nonempty_str(pcfg.get("model")) or not isinstance(pcfg.get("api_key_env"), str):
                    errors.append(f"{ctx} uses live provider {provider} with incomplete provider configuration")
                if not approved:
                    errors.append(f"{ctx} uses live provider {provider} without live_calls_approved true")
                if max_calls is None:
                    errors.append(f"{ctx} uses live provider {provider} without approval.max_calls")

    if mode in LIVE_MODES:
        if approval is None:
            errors.append("live mode requires approval.live_calls_approved true and approval.max_calls")
        else:
            if not approved:
                errors.append("live mode requires approval.live_calls_approved true")
            if max_calls is None and raw_max is None:
                errors.append("live mode requires approval.max_calls")
        pcfg = providers.get(mode) if isinstance(providers, dict) else None
        if not isinstance(pcfg, dict):
            errors.append(f"live mode {mode} requires providers.{mode} with model and api_key_env")
        else:
            if not _nonempty_str(pcfg.get("model")):
                errors.append(f"live mode {mode} requires providers.{mode}.model")
            env_name = pcfg.get("api_key_env")
            if not isinstance(env_name, str) or not ENV_NAME_RE.fullmatch(env_name):
                errors.append(f"live mode {mode} requires providers.{mode}.api_key_env as an environment variable name")
    return errors


def load_provider_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load provider configuration, or return the offline default when omitted."""
    if path is None:
        return default_provider_config()
    raw = Path(path).read_text(encoding="utf-8")
    data = load_json_strict(raw)
    errors = validate_provider_config(data)
    if errors:
        raise ValueError("invalid provider config: " + "; ".join(errors))
    return data


def resolve_provider(config: dict[str, Any] | None, role: str) -> dict[str, Any]:
    """Resolve the provider for one role. Makes no network call and returns no secret."""
    if role not in ROLES:
        raise ValueError(f"unknown role: {role}")
    if config is None:
        config = default_provider_config()
    errors = validate_provider_config(config)
    if errors:
        raise ValueError("invalid provider config: " + "; ".join(errors))

    mode = config.get("mode", "offline")
    roles = config.get("roles") or {}
    role_cfg = roles.get(role)
    if role_cfg is not None:
        provider = role_cfg["provider"]
        model = role_cfg["model"].strip()
        max_output_tokens = role_cfg.get("max_output_tokens")
    else:
        provider = mode
        if provider == "offline":
            model = "offline"
            max_output_tokens = None
        else:
            pcfg = config["providers"][provider]
            model = pcfg["model"].strip()
            max_output_tokens = None

    if provider == "offline":
        return {
            "role": role,
            "provider": "offline",
            "model": model,
            "mode": "offline",
            "live": False,
            "live_calls_approved": False,
            "offline_default": True,
            **DRAFT_FLAGS,
            "note": "Offline deterministic mode. No network call is made and no provider key is needed.",
        }

    approval = config["approval"]
    pcfg = config["providers"][provider]
    result: dict[str, Any] = {
        "role": role,
        "provider": provider,
        "model": model,
        "mode": mode,
        "live": True,
        "live_calls_approved": bool(approval.get("live_calls_approved")),
        "max_calls": approval.get("max_calls"),
        "api_key_env": pcfg["api_key_env"],
        "offline_default": False,
        **DRAFT_FLAGS,
        "note": "Provider configuration only. No call is made here. Live calls require explicit runtime approval and the named environment variable.",
    }
    if max_output_tokens is not None:
        result["max_output_tokens"] = max_output_tokens
    if "base_url" in pcfg:
        result["base_url"] = pcfg["base_url"]
    return result


def provider_config_summary(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a JSON-serializable summary without secret values."""
    if config is None:
        config = default_provider_config()
    errors = validate_provider_config(config)
    if errors:
        return {"status": "invalid", "errors": errors, **DRAFT_FLAGS}
    return {
        "status": "ok",
        "schema_version": config["schema_version"],
        "mode": config["mode"],
        "provider_names": sorted((config.get("providers") or {}).keys()),
        "roles_configured": sorted((config.get("roles") or {}).keys()),
        "live_calls_approved": bool((config.get("approval") or {}).get("live_calls_approved")) if config.get("approval") else False,
        "note": "Configuration summary only. Secret values are never stored or returned. No network call is made.",
        **DRAFT_FLAGS,
    }


def provider_config_json(path: str | Path | None = None) -> str:
    return json.dumps(load_provider_config(path), indent=2, ensure_ascii=False) + "\n"
