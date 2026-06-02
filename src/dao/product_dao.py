from typing import List, Optional

from ..models.product import Product
from .base import BaseDAO


class ProductDAO(BaseDAO):
    table = "products"

    def _row_to_entity(self, row) -> Product:
        return Product(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            price=float(row["price"]),
            stock=int(row["stock"]),
        )

    def list_all(self) -> List[Product]:
        return self._query_all(
            "SELECT id, name, description, price, stock FROM products ORDER BY id"
        )

    def find_by_id(self, product_id: int) -> Optional[Product]:
        return self._query_one(
            "SELECT id, name, description, price, stock FROM products WHERE id = ?",
            (product_id,),
        )

    def create(self, name: str, description: str, price: float, stock: int) -> int:
        return self._insert_returning_id(
            "INSERT INTO products (name, description, price, stock) VALUES (?, ?, ?, ?)",
            (name, description, price, stock),
        )

    def update(self, product_id: int, name: str, description: str,
               price: float, stock: int) -> None:
        self._execute(
            "UPDATE products SET name = ?, description = ?, price = ?, stock = ? "
            "WHERE id = ?",
            (name, description, price, stock, product_id),
        )

    def delete(self, product_id: int) -> None:
        self._execute("DELETE FROM products WHERE id = ?", (product_id,))

    def decrement_stock(self, product_id: int, quantity: int) -> bool:
        conn = self._db.connection()
        with conn:
            cur = conn.execute(
                "UPDATE products SET stock = stock - ? "
                "WHERE id = ? AND stock >= ?",
                (quantity, product_id, quantity),
            )
            return cur.rowcount > 0
