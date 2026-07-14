from pathlib import Path

import pytest

from onboarding_pilot.exceptions import TemplateRenderError
from onboarding_pilot.rendering import TemplateRenderer


def test_jinja_renderer_escapes_html(tmp_path: Path):
    (tmp_path / "template.html").write_text("{{ value }}", encoding="utf-8")
    rendered = TemplateRenderer(tmp_path).render_file("template.html", {"value": "<script>"})
    assert "&lt;script&gt;" in rendered


def test_jinja_renderer_rejects_missing_variables(tmp_path: Path):
    (tmp_path / "template.txt").write_text("{{ missing }}", encoding="utf-8")
    with pytest.raises(TemplateRenderError):
        TemplateRenderer(tmp_path).render_file("template.txt", {})
