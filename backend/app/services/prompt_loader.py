"""Prompt template loader — reads .md templates from prompt_templates/ directory."""
import os
from pathlib import Path
from jinja2 import Template

TEMPLATE_DIR = Path(__file__).parent.parent / "prompt_templates"


def load_template(name: str, **kwargs) -> str:
    """Load a prompt template by name and render with kwargs."""
    filepath = TEMPLATE_DIR / f"{name}.md"
    if not filepath.exists():
        raise FileNotFoundError(f"Prompt template '{name}' not found at {filepath}")
    raw = filepath.read_text(encoding="utf-8")
    return Template(raw).render(**kwargs)
