"""Dependency-free checker for the JSON schemas bundled in ``schemas/``.

Only the small draft 2020-12 subset used by those schemas is supported:
``type``, ``enum``, ``const``, ``pattern``, ``minLength``, ``minimum``,
``required``, ``properties``, ``additionalProperties``, ``items``,
``minItems``, ``maxItems``, ``uniqueItems`` and local ``$ref`` values
(``#/$defs/...`` or another file in the same folder).

This is a structural check only. It never authenticates sources, verifies
legal accuracy or decides whether a record is ready for any external action.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .knowledge_paths import knowledge_path
from .validation import load_json_file_strict

_TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "boolean": (bool,),
    "null": (type(None),),
}


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    classes = _TYPES.get(expected)
    if classes is None:
        return True
    if expected == "boolean":
        return isinstance(value, bool)
    if isinstance(value, bool) and expected in ("integer", "number"):
        return False
    return isinstance(value, classes)


def _resolve_ref(root: dict[str, Any], base: Path, ref: str) -> dict[str, Any]:
    if ref.startswith("#/"):
        node: Any = root
        for part in ref[2:].split("/"):
            node = node[part]
        return node
    file_part, _, pointer = ref.partition("#/")
    target = base / file_part if file_part else base
    if not target.is_file():
        raise ValueError(f"unresolved schema reference: {ref}")
    document = load_json_file_strict(target)
    node = document
    if pointer:
        for part in pointer.split("/"):
            node = node[part]
    return node


def validate_instance(
    instance: Any,
    schema: dict[str, Any],
    *,
    root: dict[str, Any] | None = None,
    base: Path | None = None,
    path: str = "$",
) -> list[str]:
    """Return human-readable errors for ``instance`` against ``schema``."""
    if not isinstance(schema, dict):
        return [f"{path}: schema fragment must be an object"]
    root = schema if root is None else root
    errors: list[str] = []
    if "$ref" in schema:
        target = _resolve_ref(root, base or Path("."), str(schema["$ref"]))
        errors.extend(validate_instance(instance, target, root=root, base=base, path=path))
        return errors

    expected = schema.get("type")
    if expected is not None:
        options = expected if isinstance(expected, list) else [expected]
        if not any(_type_matches(instance, str(option)) for option in options):
            errors.append(f"{path}: expected type {expected}, got {type(instance).__name__}")
            return errors
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: must equal {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: must be one of {schema['enum']}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']} characters")
        if "pattern" in schema and not re.search(str(schema["pattern"]), instance):
            errors.append(f"{path}: does not match pattern {schema['pattern']}")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        if schema.get("uniqueItems"):
            import json

            seen = [json.dumps(item, sort_keys=True, ensure_ascii=False) for item in instance]
            if len(seen) != len(set(seen)):
                errors.append(f"{path}: items must be unique")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(instance):
                errors.extend(validate_instance(item, item_schema, root=root, base=base, path=f"{path}[{index}]"))
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required key {key}")
        raw_properties = schema.get("properties")
        properties: dict[str, Any] = raw_properties if isinstance(raw_properties, dict) else {}
        for key, value in instance.items():
            if key in properties:
                errors.extend(validate_instance(value, properties[key], root=root, base=base, path=f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected key {key}")
    return errors


def schema_path(name: str) -> Path:
    """Return a bundled or repository schema path by file name."""
    if not isinstance(name, str) or not name.strip() or "/" in name or "\\" in name or ".." in name:
        raise ValueError("schema name must be a plain file name from schemas/")
    return knowledge_path(Path("schemas") / name)


def resolve_schema(schema: str | Path) -> Path:
    """Return the schema file for a bundled name (for example ``eval-case``) or a path."""
    if isinstance(schema, Path):
        if not schema.is_file():
            raise ValueError(f"schema file does not exist: {schema}")
        return schema
    candidate = Path(schema)
    if candidate.is_file():
        return candidate
    name = schema if schema.endswith(".json") else f"{schema}.schema.json"
    path = schema_path(name)
    if not path.is_file():
        raise ValueError(f"schema not found: {schema}")
    return path


def validate_document(document: Any, schema_name: str) -> dict[str, Any]:
    """Validate one JSON document against one named schema and return a report."""
    return validate_against_path(document, resolve_schema(schema_name))


def validate_against_path(document: Any, path: str | Path) -> dict[str, Any]:
    """Validate one JSON document against one schema file and return a report."""
    target = Path(path)
    if not target.is_file():
        raise ValueError(f"schema file does not exist: {target}")
    schema = load_json_file_strict(target)
    if not isinstance(schema, dict):
        raise ValueError(f"schema is not a JSON object: {target.name}")
    errors = validate_instance(document, schema, base=target.parent)
    return {
        "status": "valid" if not errors else "invalid",
        "schema": target.name,
        "errors": errors,
        "structural_only": True,
        "human_review_required": True,
        "note": "JSON Schema structure only. It does not verify legal accuracy, source authenticity or authority to act.",
    }
