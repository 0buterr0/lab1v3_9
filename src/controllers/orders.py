from ..core.http_types import Request, Response
from ..core.logger import get_logger
from ..core.templating import TemplateEngine
from ..dao.order_dao import OrderDAO
from ..dao.product_dao import ProductDAO
from .base import BaseController

log = get_logger(__name__)


class OrdersController(BaseController):
    def __init__(self, templates: TemplateEngine,
                 product_dao: ProductDAO, order_dao: OrderDAO) -> None:
        super().__init__(templates)
        self._products = product_dao
        self._orders = order_dao

    def my_orders(self, request: Request) -> Response:
        items = self._orders.list_for_user(request.user.id)
        return self.render("orders/list.html", request,
                           orders=items, message=request.query.get("msg"))

    def create(self, request: Request) -> Response:
        if request.user.blacklisted:
            return Response.html(
                "<h1>403</h1><p>Ви у чорному списку, замовлення недоступні.</p>",
                status=403,
            )
        err = self.require_form(request, "product_id", "quantity")
        if err is not None:
            return err
        try:
            pid = int(request.form["product_id"])
            qty = int(request.form["quantity"])
        except ValueError:
            return Response.html("<h1>400</h1><p>Invalid product/quantity</p>", status=400)
        if qty <= 0:
            return self.redirect(f"/products/{pid}?error=qty")

        product = self._products.find_by_id(pid)
        if product is None:
            return Response.not_found("Product not found")
        if not self._products.decrement_stock(pid, qty):
            return self.redirect(f"/products/{pid}?error=stock")

        total = round(product.price * qty, 2)
        order_id = self._orders.create(request.user.id, pid, qty, total)
        log.info("User %s created order %d (product=%d qty=%d total=%.2f)",
                 request.user.username, order_id, pid, qty, total)
        return self.redirect("/orders?msg=created")

    def pay(self, request: Request) -> Response:
        try:
            order_id = int(request.path_params["id"])
        except (KeyError, ValueError):
            return Response.not_found()
        order = self._orders.find_by_id(order_id)
        if order is None or order.user_id != request.user.id:
            return Response.not_found("Order not found")
        if order.status != "new":
            return self.redirect("/orders?msg=already")
        self._orders.set_status(order_id, "paid")
        log.info("Order %d paid by %s", order_id, request.user.username)
        return self.redirect("/orders?msg=paid")
