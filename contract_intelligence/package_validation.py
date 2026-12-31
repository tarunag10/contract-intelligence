"""Live package validation used by the CLI and release-document checks."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 fallback
    import tomli as tomllib  # type: ignore[no-redef]

from .validation import (
    ISSUE_KEYS,
    PROCESS_ONLY_CHECKS,
    AUTHORITY_ONLY_CHECKS,
    REQUIRED_CHECKS,
    ROLES,
    SCOPES,
    load_json_file_strict,
    validate_request,
)

REQUIRED_FILES = (
    "SKILL.md",
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "pyproject.toml",
    "plugin.json",
    ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".cursor-plugin/plugin.json",
    "gemini-extension.json",
    "core/OPERATING_STANDARD.md",
    "core/EVIDENCE_AND_RISK.md",
    "core/SOURCE_POLICY.md",
    "knowledge/authorities/source-index.json",
    "knowledge/authorities/rules.json",
    "knowledge/clauses/playbook.json",
    "knowledge/clauses/issue-catalogue.json",
    "knowledge/workflows/ROUTER.md",
    "knowledge/workflows/stages.json",
    "knowledge/workflows/profiles.json",
    "knowledge/agents/registry.json",
    "knowledge/agents/PROTOCOL.md",
    "knowledge/agents/ISSUE_KEYS.md",
    "knowledge/agents/evals/cases.json",
    "formal/lean-toolchain",
    "formal/lakefile.toml",
    "formal/ContractReview.lean",
    "formal/Main.lean",
    "formal/Audit.lean",
    "formal/ContractReview/Evidence.lean",
    "formal/ContractReview/Review.lean",
    "formal/ContractReview/Deadlines.lean",
    "formal/ContractReview/Tests.lean",
    "formal-bridge/formalisation-schema.json",
    "formal-bridge/rule-mapping.json",
    "formal-bridge/knowledge-baseline.json",
    "formal-bridge/contractreview_bridge.py",
    "formal-bridge/check_axioms.py",
    "tools/check_release_docs.py",
    "tools/package_release.py",
)

SOURCE_KEYS = (
    "id",
    "title",
    "url",
    "authority_type",
    "jurisdiction",
    "last_verified_date",
    "verification_status",
    "scope_note",
    "monitor",
    "licence",
    "effective_date",
)
RULE_KEYS = (
    "id",
    "proposition",
    "source_id",
    "authority_url",
    "reference",
    "authority_type",
    "jurisdiction",
    "effective_date",
    "applicability",
    "transitional_or_scope_note",
    "last_verified_date",
    "verification_status",
    "legal_reviewer_approved",
)
PLAYBOOK_KEYS = (
    "clause_id",
    "clause_family",
    "market_position",
    "fallback_position",
    "unacceptable_position",
    "rationale",
    "risk_tags",
    "approval_role",
    "mandatory_evidence",
)

EXPECTED_PROFILES = (
    "commercial supply of goods",
    "supply of services",
    "saas",
    "software licence",
    "distribution",
    "agency",
    "reseller",
    "manufacturing or oem",
    "logistics",
    "construction or engineering subcontract",
    "facilities management",
    "consultancy",
    "marketing or sponsorship",
    "data processing",
    "settlement agreement",
    "framework agreement",
)


def _version(root: Path) -> str:
    try:
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        version = data.get("project", {}).get("version")
        if isinstance(version, str) and version:
            return version
    except (OSError, tomllib.TOMLDecodeError):
        pass
    try:
        data = load_json_file_strict(root / "plugin.json")
        if isinstance(data.get("version"), str):
            return data["version"]
    except (OSError, ValueError):
        pass
    try:
        from importlib.metadata import PackageNotFoundError, version as installed_version

        return installed_version("contract-intelligence-skill")
    except (ImportError, PackageNotFoundError, ValueError):
        return "0.0.0"


def package_version(root: str | Path | None = None) -> str:
    """Return the package version reported by pyproject, plugin metadata or the wheel."""
    root_path = Path(root).resolve() if root is not None else Path(__file__).resolve().parent.parent
    return _version(root_path)


def _load(root: Path, rel: str, errors: list[str]) -> Any:
    path = root / rel
    if not path.is_file():
        errors.append(f"missing file: {rel}")
        return None
    try:
        return load_json_file_strict(path)
    except (OSError, ValueError) as exc:
        errors.append(f"{rel}: invalid JSON: {exc}")
        return None


def validate_package(root: str | Path | None = None, today: date | None = None) -> dict[str, Any]:
    root_path = Path(root).resolve() if root is not None else Path(__file__).resolve().parent.parent
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        if not (root_path / rel).is_file():
            errors.append(f"required file missing: {rel}")

    sources = _load(root_path, "knowledge/authorities/source-index.json", errors)
    rules = _load(root_path, "knowledge/authorities/rules.json", errors)
    playbook = _load(root_path, "knowledge/clauses/playbook.json", errors)
    issue_catalogue = _load(root_path, "knowledge/clauses/issue-catalogue.json", errors)
    stages = _load(root_path, "knowledge/workflows/stages.json", errors)
    profiles = _load(root_path, "knowledge/workflows/profiles.json", errors)
    registry = _load(root_path, "knowledge/agents/registry.json", errors)
    cases = _load(root_path, "knowledge/agents/evals/cases.json", errors)

    counts = {
        "sources": len(sources) if isinstance(sources, list) else 0,
        "rules": len(rules) if isinstance(rules, list) else 0,
        "playbook_entries": len(playbook.get("entries", [])) if isinstance(playbook, dict) else (len(playbook) if isinstance(playbook, list) else 0),
        "profiles": len(profiles) if isinstance(profiles, list) else 0,
        "stages": len(stages) if isinstance(stages, list) else 0,
        "authorities": len(sources) if isinstance(sources, list) else 0,
        "eval_cases": len(cases) if isinstance(cases, list) else 0,
        "roles": len(registry.get("roles", [])) if isinstance(registry, dict) else 0,
        "templates": len(list((root_path / "templates").rglob("*.md"))) if (root_path / "templates").is_dir() else 0,
        "prompts": len(list((root_path / "knowledge/agents/prompts").glob("*.md"))) if (root_path / "knowledge/agents/prompts").is_dir() else 0,
        "schemas": len(list((root_path / "schemas").glob("*.json"))) if (root_path / "schemas").is_dir() else 0,
        "workflows": len(stages) if isinstance(stages, list) else 0,
    }

    if isinstance(sources, list):
        ids: set[str] = set()
        if len(sources) < 30:
            errors.append("source-index.json must contain at least 30 seeded sources")
        for i, source in enumerate(sources):
            if not isinstance(source, dict):
                errors.append(f"sources[{i}] must be an object")
                continue
            for key in SOURCE_KEYS:
                if key not in source:
                    errors.append(f"sources[{i}] missing key: {key}")
            sid = source.get("id")
            if not isinstance(sid, str) or not sid:
                errors.append(f"sources[{i}].id must be non-empty")
            elif sid in ids:
                errors.append(f"duplicate source id: {sid}")
            else:
                ids.add(sid)
            url = source.get("url")
            if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                errors.append(f"sources[{i}].url must be an http(s) URL")
    if isinstance(rules, list):
        ids = set()
        rule_ids: set[str] = set()
        if len(rules) < 25:
            errors.append("rules.json must contain at least 25 seeded rules")
        required_rule_ids = {
            "r-limitation-simple",
            "r-limitation-deed",
            "r-third-party-rights",
            "r-ucta-reasonableness",
            "r-cra-unfair-terms",
            "r-company-execution",
            "r-part36-costs",
            "r-cpr-disclosure",
        }
        for i, rule in enumerate(rules):
            if not isinstance(rule, dict):
                errors.append(f"rules[{i}] must be an object")
                continue
            for key in RULE_KEYS:
                if key not in rule:
                    errors.append(f"rules[{i}] missing key: {key}")
            rid = rule.get("id")
            if not isinstance(rid, str) or not rid:
                errors.append(f"rules[{i}].id must be non-empty")
            elif rid in ids:
                errors.append(f"duplicate rule id: {rid}")
            else:
                ids.add(rid)
                rule_ids.add(rid)
            if rule.get("legal_reviewer_approved") is not False:
                errors.append(f"rules[{i}].legal_reviewer_approved must be false in the foundation")
        missing_rules = sorted(required_rule_ids - rule_ids)
        if missing_rules:
            errors.append("rules.json missing required candidate rule IDs: " + ", ".join(missing_rules))
    entries = playbook.get("entries") if isinstance(playbook, dict) else playbook
    if isinstance(entries, list):
        if len(entries) < 20:
            errors.append("playbook.json must contain at least 20 clause entries")
        ids = set()
        for i, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f"playbook entries[{i}] must be an object")
                continue
            for key in PLAYBOOK_KEYS:
                if key not in entry:
                    errors.append(f"playbook entries[{i}] missing key: {key}")
            pid = entry.get("clause_id")
            if not isinstance(pid, str) or not pid:
                errors.append(f"playbook entries[{i}].clause_id must be non-empty")
            elif pid in ids:
                errors.append(f"duplicate playbook id: {pid}")
            else:
                ids.add(pid)
    else:
        errors.append("playbook.json must hold an entries list")
    if isinstance(playbook, dict):
        note = str(playbook.get("playbook_note", "")).lower()
        if "not" not in note or "law" not in note:
            errors.append("playbook.json must state that the playbook is internal guidance and not a statement of law")
    if isinstance(issue_catalogue, list):
        for i, entry in enumerate(issue_catalogue):
            if not isinstance(entry, dict):
                errors.append(f"issue catalogue[{i}] must be an object")
                continue
            for key in ("clause_family", "common_failure_modes", "required_facts", "related_authority_ids", "test_case_ids"):
                if key not in entry:
                    errors.append(f"issue catalogue[{i}] missing key: {key}")
    elif issue_catalogue is not None:
        errors.append("issue-catalogue.json must be a list")
    if isinstance(stages, list):
        if len(stages) != 15:
            errors.append(f"stages.json must contain exactly 15 stages (found {len(stages)})")
        for i, stage in enumerate(stages):
            if not isinstance(stage, dict) or not isinstance(stage.get("id"), str) or not isinstance(stage.get("name"), str):
                errors.append(f"stages[{i}] must have string id and name")
    if isinstance(profiles, list):
        if len(profiles) != 16:
            errors.append(f"profiles.json must contain exactly 16 profiles (found {len(profiles)})")
        profile_ids = set()
        names = set()
        for i, profile in enumerate(profiles):
            if not isinstance(profile, dict):
                errors.append(f"profiles[{i}] must be an object")
                continue
            names.add(str(profile.get("name", "")).strip().lower())
            pid = profile.get("id")
            if not isinstance(pid, str) or not pid:
                errors.append(f"profiles[{i}].id must be non-empty")
            elif pid in profile_ids:
                errors.append(f"duplicate profile id: {pid}")
            else:
                profile_ids.add(pid)
            if not isinstance(profile.get("normal_route"), (list, str)) or not isinstance(profile.get("material_exception"), (list, str)):
                errors.append(f"profiles[{i}] must have normal_route and material_exception")
        missing_profiles = [name for name in EXPECTED_PROFILES if name not in names]
        if missing_profiles:
            errors.append("profiles.json missing expected profiles: " + ", ".join(missing_profiles))

    # Registry must match the canonical team constants exactly.
    if isinstance(registry, dict):
        roles = registry.get("roles")
        if not isinstance(roles, list) or len(roles) != 10:
            errors.append("registry.json must contain exactly 10 roles")
        else:
            listed = {}
            for role in roles:
                if not isinstance(role, dict) or not isinstance(role.get("id"), str):
                    errors.append("registry role must have string id")
                    continue
                listed[role["id"]] = role
            if set(listed) != set(ROLES):
                errors.append("registry role IDs do not match the canonical role set")
            for role_id, checks in REQUIRED_CHECKS.items():
                got = listed.get(role_id, {}).get("required_checks")
                if not isinstance(got, list) or tuple(got) != checks:
                    errors.append(f"registry required_checks mismatch for {role_id}")
        if registry.get("scopes") != {k: list(v) for k, v in SCOPES.items()}:
            errors.append("registry scopes do not match the canonical scope plan")
        got_process = registry.get("process_only_checks")
        if not isinstance(got_process, dict) or {k: set(v) for k, v in got_process.items() if isinstance(v, list)} != {k: set(v) for k, v in PROCESS_ONLY_CHECKS.items()}:
            errors.append("registry process_only_checks do not match the canonical set")
        got_authority = registry.get("authority_only_checks")
        if not isinstance(got_authority, dict) or {k: set(v) for k, v in got_authority.items() if isinstance(v, list)} != {k: set(v) for k, v in AUTHORITY_ONLY_CHECKS.items()}:
            errors.append("registry authority_only_checks do not match the canonical set")
        missing_checks = [cid for checks in REQUIRED_CHECKS.values() for cid in checks]
        issue_keys_text = ""
        try:
            issue_keys_text = (root_path / "knowledge/agents/ISSUE_KEYS.md").read_text(encoding="utf-8")
        except OSError:
            pass
        for key in ISSUE_KEYS:
            if key not in issue_keys_text:
                errors.append(f"ISSUE_KEYS.md missing issue key: {key}")
        del missing_checks

    if isinstance(cases, list):
        if len(cases) < 40:
            errors.append(f"eval cases must number at least 40 (found {len(cases)})")
        positive = 0
        seen_case_ids: set[str] = set()
        required_ids = {f"CI-{i:02d}" for i in range(1, 37)}
        case_ids: set[str] = set()
        validate_case: Any = None
        try:
            from .eval_grader import validate_case as _validate_case

            validate_case = _validate_case
            grader_available = True
        except Exception:  # noqa: BLE001
            grader_available = False
        for i, case in enumerate(cases):
            if not isinstance(case, dict):
                errors.append(f"eval cases[{i}] must be an object")
                continue
            cid = case.get("id")
            if not isinstance(cid, str) or not cid:
                errors.append(f"eval cases[{i}].id must be non-empty")
            elif cid in seen_case_ids:
                errors.append(f"duplicate eval case id: {cid}")
            else:
                seen_case_ids.add(cid)
                case_ids.add(cid)
            expected = case.get("expected", {})
            if isinstance(expected, dict) and expected.get("status") == "DRAFT_FOR_SOLICITOR_REVIEW":
                positive += 1
            if grader_available and validate_case is not None:
                try:
                    case_errors = validate_case(case)
                except Exception as exc:  # noqa: BLE001
                    case_errors = [f"grader exception: {exc}"]
                if case_errors:
                    errors.extend(f"{cid or i}: {msg}" for msg in case_errors[:3])
            else:
                request = case.get("request")
                request_errors = validate_request(request, today=today)
                if request_errors:
                    errors.extend(f"{cid or i}: {msg}" for msg in request_errors[:3])
                rubric = case.get("human_rubric")
                if not isinstance(rubric, dict) or len(rubric) != 10:
                    errors.append(f"{cid or i}: human_rubric must have 10 dimensions")
        if positive < 6:
            errors.append(f"eval cases must include at least 6 positive controls (found {positive})")
        missing_cases = sorted(required_ids - case_ids)
        if missing_cases:
            errors.append("eval cases missing required scenario IDs: " + ", ".join(missing_cases))

    # Formal bridge artifacts must parse and remain candidate-only.
    rule_mapping = _load(root_path, "formal-bridge/rule-mapping.json", errors)
    if isinstance(rule_mapping, dict):
        entries = rule_mapping.get("entries")
        if not isinstance(entries, list) or len(entries) < 8:
            errors.append("rule-mapping.json must contain at least 8 candidate entries")
        else:
            for entry in entries:
                if isinstance(entry, dict) and entry.get("status") != "candidate":
                    errors.append("rule-mapping entries must keep status 'candidate'")
    _load(root_path, "formal-bridge/formalisation-schema.json", errors)
    _load(root_path, "formal-bridge/knowledge-baseline.json", errors)

    # The bundled wheel reference data must match canonical knowledge and schemas.
    errors.extend(check_reference_bundle_sync(root_path))

    # Schema and host manifest JSON must parse.
    schemas_dir = root_path / "schemas"
    if schemas_dir.is_dir():
        for schema_path in sorted(schemas_dir.glob("*.json")):
            try:
                load_json_file_strict(schema_path)
            except (OSError, ValueError) as exc:
                errors.append(f"schemas/{schema_path.name}: invalid JSON: {exc}")

    return {
        "status": "ok" if not errors else "failed",
        "version": _version(root_path),
        "counts": counts,
        "errors": errors,
        "note": "Structural package validation only. It does not verify legal accuracy, current law, host behaviour or lawyer approval.",
    }


REFERENCE_FIXED_FILES = (
    "knowledge/agents/registry.json",
    "knowledge/agents/ISSUE_KEYS.md",
    "knowledge/agents/PROTOCOL.md",
    "knowledge/agents/evals/cases.json",
    "knowledge/agents/evals/holdout_cases.json",
    "knowledge/agents/evals/HUMAN_RUBRIC.md",
    "knowledge/authorities/source-index.json",
    "knowledge/authorities/rules.json",
    "knowledge/authorities/conflicts.json",
    "knowledge/clauses/playbook.json",
    "knowledge/clauses/fallback-positions.json",
    "knowledge/workflows/profiles.json",
    "knowledge/workflows/stages.json",
)


def reference_bundle_managed_files(root: str | Path) -> list[str]:
    """List canonical files that must have an exact copy in the wheel bundle."""
    root_path = Path(root)
    files = list(REFERENCE_FIXED_FILES)
    prompts_dir = root_path / "knowledge/agents/prompts"
    if prompts_dir.is_dir():
        files.extend(
            str(path.relative_to(root_path)).replace("\\", "/")
            for path in sorted(prompts_dir.glob("*.md"))
        )
    schemas_dir = root_path / "schemas"
    if schemas_dir.is_dir():
        files.extend(
            str(path.relative_to(root_path)).replace("\\", "/")
            for path in sorted(schemas_dir.glob("*.json"))
        )
    return sorted(files)


def check_reference_bundle_sync(root: str | Path | None = None) -> list[str]:
    """Return errors when the package reference bundle differs from canonical files."""
    root_path = Path(root).resolve() if root is not None else Path(__file__).resolve().parent.parent
    bundle = root_path / "contract_intelligence" / "reference"
    errors: list[str] = []
    canonical_files = reference_bundle_managed_files(root_path)
    if not (root_path / "knowledge").is_dir() or not (root_path / "schemas").is_dir():
        return ["canonical knowledge/ or schemas/ directory is missing; cannot verify reference bundle"]
    expected = set(canonical_files)
    actual: set[str] = set()
    if bundle.is_dir():
        for path in bundle.rglob("*"):
            if path.is_file():
                actual.add(str(path.relative_to(bundle)).replace("\\", "/"))
    else:
        errors.append("contract_intelligence/reference bundle directory is missing")
    for rel in sorted(expected - actual):
        errors.append(f"reference bundle is missing canonical file: {rel}")
    for rel in sorted(actual - expected):
        errors.append(f"reference bundle has unmanaged extra file: {rel}")
    for rel in sorted(expected & actual):
        canonical_path = root_path / rel
        bundle_path = bundle / rel
        if not canonical_path.is_file():
            errors.append(f"canonical file is missing: {rel}")
            continue
        if canonical_path.read_bytes() != bundle_path.read_bytes():
            errors.append(f"reference bundle differs from canonical file: {rel}")
    return errors


def validate_reference_bundle(bundle_root: str | Path | None = None) -> dict[str, Any]:
    """Validate the reference bundle shipped inside a wheel.

    Checks the registry, eval cases, prompts and schemas without requiring the
    full repository checkout.
    """
    root = Path(bundle_root).resolve() if bundle_root is not None else Path(__file__).resolve().parent / "reference"
    errors: list[str] = []
    registry = _load(root, "knowledge/agents/registry.json", errors)
    cases = _load(root, "knowledge/agents/evals/cases.json", errors)
    holdout = _load(root, "knowledge/agents/evals/holdout_cases.json", errors)
    rubric_path = root / "knowledge/agents/evals/HUMAN_RUBRIC.md"
    if not rubric_path.is_file():
        errors.append("bundled human rubric is missing")
    if isinstance(holdout, list) and len(holdout) < 4:
        errors.append("bundled holdout cases must number at least 4")
    playbook = _load(root, "knowledge/clauses/playbook.json", errors)
    fallback = _load(root, "knowledge/clauses/fallback-positions.json", errors)
    conflicts = _load(root, "knowledge/authorities/conflicts.json", errors)
    profiles = _load(root, "knowledge/workflows/profiles.json", errors)
    stages = _load(root, "knowledge/workflows/stages.json", errors)
    playbook_entries = playbook.get("entries") if isinstance(playbook, dict) else None
    fallback_entries = fallback.get("entries") if isinstance(fallback, dict) else None
    conflict_entries = conflicts.get("conflicts") if isinstance(conflicts, dict) else None
    if not isinstance(playbook_entries, list) or not playbook_entries:
        errors.append("bundled playbook must contain a non-empty entries list")
    if not isinstance(fallback_entries, list) or not fallback_entries:
        errors.append("bundled fallback positions must contain a non-empty entries list")
    elif isinstance(playbook_entries, list):
        playbook_ids = {e.get("clause_id") for e in playbook_entries if isinstance(e, dict)}
        fallback_ids = {e.get("clause_id") for e in fallback_entries if isinstance(e, dict)}
        missing_fallback = sorted(str(x) for x in playbook_ids - fallback_ids if x is not None)
        if missing_fallback:
            errors.append("bundled fallback positions miss playbook clauses: " + ", ".join(missing_fallback))
    if not isinstance(conflict_entries, list) or not conflict_entries:
        errors.append("bundled conflict map must contain a non-empty conflicts list")
    if not isinstance(profiles, list) or not profiles:
        errors.append("bundled workflow profiles must be a non-empty list")
    if not isinstance(stages, list) or not stages:
        errors.append("bundled workflow stages must be a non-empty list")
    if isinstance(registry, dict):
        roles = registry.get("roles")
        if not isinstance(roles, list) or len(roles) != 10:
            errors.append("bundled registry must contain exactly 10 roles")
        else:
            listed = {r.get("id"): r for r in roles if isinstance(r, dict)}
            if set(listed) != set(ROLES):
                errors.append("bundled registry role IDs mismatch")
            for role_id, checks in REQUIRED_CHECKS.items():
                got = listed.get(role_id, {}).get("required_checks")
                if not isinstance(got, list) or tuple(got) != checks:
                    errors.append(f"bundled registry required_checks mismatch for {role_id}")
    if isinstance(cases, list):
        if len(cases) < 40:
            errors.append("bundled eval cases must number at least 40")
        try:
            from .eval_grader import validate_case

            for i, case in enumerate(cases):
                if not isinstance(case, dict):
                    errors.append(f"bundled case[{i}] must be an object")
                    continue
                for msg in validate_case(case)[:3]:
                    errors.append(f"{case.get('id', i)}: {msg}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"bundled eval grader unavailable: {exc}")
    schema_dir = root / "schemas"
    schema_paths = sorted(schema_dir.glob("*.json")) if schema_dir.is_dir() else []
    if not schema_paths:
        errors.append("bundled schemas missing")
    for path in schema_paths:
        try:
            load_json_file_strict(path)
        except (OSError, ValueError) as exc:
            errors.append(f"bundled schema {path.name}: {exc}")
    prompts_dir = root / "knowledge/agents/prompts"
    prompt_count = len(list(prompts_dir.glob("*.md"))) if prompts_dir.is_dir() else 0
    if prompt_count != 10:
        errors.append(f"bundled prompts must number 10 (found {prompt_count})")
    return {
        "status": "ok" if not errors else "failed",
        "bundle_root": str(root),
        "counts": {
            "roles": len(registry.get("roles", [])) if isinstance(registry, dict) else 0,
            "eval_cases": len(cases) if isinstance(cases, list) else 0,
            "holdout_cases": len(holdout) if isinstance(holdout, list) else 0,
            "schemas": len(schema_paths),
            "prompts": prompt_count,
        },
        "errors": errors,
        "note": "Reference-bundle structural validation only; not legal approval.",
    }
