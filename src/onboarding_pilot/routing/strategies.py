from __future__ import annotations

from jinja2 import StrictUndefined, Template


def render_recipient_template(template: str, values: dict[str, object]) -> str:
    return Template(template, undefined=StrictUndefined, autoescape=False).render(**values).strip()
