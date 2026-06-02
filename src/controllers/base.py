from typing import Optional

from ..core.http_types import Request, Response
from ..core.templating import TemplateEngine


class BaseController:
    """Базовий контролер: інкапсулює шаблонизатор і дає шорткати для рендерингу.

    Конкретні контролери успадковують і додають методи-обробники. Поліморфізм
    проявляється в тому, що front controller однаково викликає будь-який метод
    (Request) -> Response незалежно від конкретного класу.
    """

    def __init__(self, templates: TemplateEngine) -> None:
        self._templates = templates

    def render(self, template: str, request: Request, status: int = 200, **ctx) -> Response:
        full_ctx = {"current_user": request.user, **ctx}
        body = self._templates.render(template, **full_ctx)
        return Response.html(body, status=status)

    @staticmethod
    def redirect(location: str, status: int = 303) -> Response:
        return Response.redirect(location, status=status)

    @staticmethod
    def require_form(request: Request, *names: str) -> Optional[Response]:
        missing = [n for n in names if not request.form.get(n)]
        if missing:
            return Response.html(
                f"<h1>400</h1><p>Missing form fields: {', '.join(missing)}</p>",
                status=400,
            )
        return None
