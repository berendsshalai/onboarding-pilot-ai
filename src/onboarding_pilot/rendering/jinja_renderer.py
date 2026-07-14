from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from onboarding_pilot.exceptions import TemplateRenderError
from onboarding_pilot.privacy.redaction import mask_email, mask_phone


def default_text(value: Any, fallback: str = "Not provided") -> str:
    return fallback if value in {None, ""} else str(value)


def join_values(value: Any, separator: str = ", ") -> str:
    if isinstance(value, (list, tuple)):
        return separator.join(str(item) for item in value)
    return str(value)


def format_date(value: Any, fmt: str = "%Y-%m-%d") -> str:
    return value.strftime(fmt) if hasattr(value, "strftime") else str(value)


class TemplateRenderer:
    def __init__(self, root: Path):
        self.root = root
        self.env = Environment(
            loader=FileSystemLoader(str(root)),
            autoescape=select_autoescape(["html", "xml"]),
            undefined=StrictUndefined,
        )
        self.env.filters.update(
            default_text=default_text,
            format_date=format_date,
            join_values=join_values,
            mask_email=mask_email,
            mask_phone=mask_phone,
        )

    def render_string(self, template: str, values: dict[str, Any]) -> str:
        try:
            return self.env.from_string(template).render(**values)
        except Exception as exc:
            raise TemplateRenderError("subject template rendering failed") from exc

    def render_file(self, relative_path: str, values: dict[str, Any]) -> str:
        try:
            return self.env.get_template(relative_path).render(**values)
        except Exception as exc:
            raise TemplateRenderError(f"template rendering failed for {relative_path}") from exc
