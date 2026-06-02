from ..core.http_types import Request, Response
from ..core.logger import get_logger
from ..core.security import verify_password
from ..core.templating import TemplateEngine
from ..dao.user_dao import UserDAO
from .base import BaseController

log = get_logger(__name__)


class AuthController(BaseController):
    def __init__(self, templates: TemplateEngine, user_dao: UserDAO) -> None:
        super().__init__(templates)
        self._users = user_dao

    def login_form(self, request: Request) -> Response:
        if request.user is not None:
            return self.redirect("/")
        return self.render(
            "login.html", request,
            error=request.query.get("error"),
            next=request.query.get("next", "/"),
        )

    def login(self, request: Request) -> Response:
        err = self.require_form(request, "username", "password")
        if err is not None:
            return err
        username = request.form["username"].strip()
        password = request.form["password"]
        next_url = request.form.get("next") or "/"

        user = self._users.find_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            log.info("Failed login for %r", username)
            return self.redirect(f"/login?error=invalid&next={next_url}")
        if user.blacklisted:
            log.info("Blacklisted user attempted login: %r", username)
            return self.redirect("/login?error=blacklisted")

        request.session["user_id"] = str(user.id)
        log.info("User %r logged in", username)
        return self.redirect(next_url)

    def logout(self, request: Request) -> Response:
        request.session.clear()
        return self.redirect("/login")
