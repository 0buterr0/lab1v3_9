from ..core.http_types import Request, Response
from ..core.templating import TemplateEngine
from ..dao.product_dao import ProductDAO
from .base import BaseController


class CatalogController(BaseController):
    def __init__(self, templates: TemplateEngine, product_dao: ProductDAO) -> None:
        super().__init__(templates)
        self._products = product_dao

    def home(self, request: Request) -> Response:
        return self.render("home.html", request)

    def list_products(self, request: Request) -> Response:
        items = self._products.list_all()
        return self.render("products/list.html", request, products=items)

    def show_product(self, request: Request) -> Response:
        try:
            pid = int(request.path_params["id"])
        except (KeyError, ValueError):
            return Response.not_found()
        product = self._products.find_by_id(pid)
        if not product:
            return Response.not_found("Product not found")
        return self.render("products/show.html", request, product=product)
