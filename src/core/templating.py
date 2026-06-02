from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import Config


class TemplateEngine:
    """Тонка обгортка над Jinja2. Інкапсулює налаштування Environment."""

    def __init__(self, templates_dir: str = Config.TEMPLATES_DIR) -> None:
        self._env = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=select_autoescape(["html", "htm", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def render(self, template_name: str, **context) -> str:
        template = self._env.get_template(template_name)
        return template.render(**context)
