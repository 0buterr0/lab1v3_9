from ..core.http_types import Request, Response
from ..core.logger import get_logger
from ..core.templating import TemplateEngine
from ..dao.order_dao import OrderDAO
from ..dao.product_dao import ProductDAO
from ..dao.user_dao import UserDAO
from .base import BaseController

log = get_logger(__name__)


class AdminController(BaseController):
    def __init__(self, templates: TemplateEngine,
                 product_dao: ProductDAO,
                 user_dao: UserDAO,
                 order_dao: OrderDAO) -> None:
        super().__init__(templates)
        self._products = product_dao
        self._users = user_dao
        self._orders = order_dao

    # --- Products CRUD -------------------------------------------------
    def list_products(self, request: Request) -> Response:
        return self.render("admin/products_list.html", request,
                           products=self._products.list_all())

    def new_product_form(self, request: Request) -> Response:
        return self.render("admin/product_form.html", request,
                           product=None, action="/admin/products")

    def create_product(self, request: Request) -> Response:
        err = self.require_form(request, "name", "price", "stock")
        if err is not None:
            return err
        try:
            price = float(request.form["price"])
            stock = int(request.form["stock"])
        except ValueError:
            return Response.html("<h1>400</h1><p>Invalid price/stock</p>", status=400)
        pid = self._products.create(
            name=request.form["name"].strip(),
            description=request.form.get("description", "").strip(),
            price=price,
            stock=stock,
        )
        log.info("Admin %s created product %d", request.user.username, pid)
        return self.redirect("/admin/products")

    def edit_product_form(self, request: Request) -> Response:
        try:
            pid = int(request.path_params["id"])
        except (KeyError, ValueError):
            return Response.not_found()
        product = self._products.find_by_id(pid)
        if product is None:
            return Response.not_found("Product not found")
        return self.render("admin/product_form.html", request,
                           product=product, action=f"/admin/products/{pid}/update")

    def update_product(self, request: Request) -> Response:
        try:
            pid = int(request.path_params["id"])
            price = float(request.form["price"])
            stock = int(request.form["stock"])
        except (KeyError, ValueError):
            return Response.html("<h1>400</h1>", status=400)
        if self._products.find_by_id(pid) is None:
            return Response.not_found("Product not found")
        self._products.update(
            pid,
            name=request.form["name"].strip(),
            description=request.form.get("description", "").strip(),
            price=price,
            stock=stock,
        )
        log.info("Admin %s updated product %d", request.user.username, pid)
        return self.redirect("/admin/products")

    def delete_product(self, request: Request) -> Response:
        try:
            pid = int(request.path_params["id"])
        except (KeyError, ValueError):
            return Response.not_found()
        self._products.delete(pid)
        log.info("Admin %s deleted product %d", request.user.username, pid)
        return self.redirect("/admin/products")

    # --- Users / blacklist --------------------------------------------
    def list_users(self, request: Request) -> Response:
        users = self._users.list_customers()
        return self.render("admin/users_list.html", request, users=users)

    def toggle_blacklist(self, request: Request) -> Response:
        try:
            uid = int(request.path_params["id"])
        except (KeyError, ValueError):
            return Response.not_found()
        user = self._users.find_by_id(uid)
        if user is None or user.role != "customer":
            return Response.not_found("User not found")
        new_value = not user.blacklisted
        self._users.set_blacklisted(uid, new_value)
        log.info("Admin %s set blacklist=%s for user %d",
                 request.user.username, new_value, uid)
        return self.redirect("/admin/users")

    # --- Orders overview ----------------------------------------------
    def list_orders(self, request: Request) -> Response:
        return self.render("admin/orders_list.html", request,
                           orders=self._orders.list_all())
