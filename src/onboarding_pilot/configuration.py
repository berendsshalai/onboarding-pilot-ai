from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from onboarding_pilot.exceptions import ConfigurationError


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid YAML in {path}") from exc
    if not isinstance(data, dict):
        raise ConfigurationError("workflow file must contain a mapping")
    return data


def schema_path() -> Path:
    return Path(__file__).with_name("schemas") / "workflow.schema.json"


def validate_workflow_dict(data: dict[str, Any]) -> None:
    schema = json.loads(schema_path().read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema).iter_errors(data), key=lambda error: list(error.path)
    )
    if errors:
        error = errors[0]
        path = ".".join(str(part) for part in error.path) or "<root>"
        raise ConfigurationError(f"workflow validation failed at {path}: {error.message}")
    if data.get("delivery", {}).get("transport") in {"smtp", "outlook"}:
        safety = data.get("safety", {})
        if safety.get("live_enabled") is True:
            return
        raise ConfigurationError(
            "live transports require safety.live_enabled=true and CLI authorization"
        )


def load_workflow(path: str | Path) -> dict[str, Any]:
    workflow_path = Path(path)
    data = load_yaml(workflow_path)
    validate_workflow_dict(data)
    data["_workflow_path"] = str(workflow_path)
    data["_workflow_root"] = str(workflow_path.parent)
    return data


def normalize_header(value: str) -> str:
    return " ".join(value.strip().casefold().split())
