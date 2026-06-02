from dataclasses import dataclass
from typing import Optional


@dataclass
class Order:
    id: int
    user_id: int
    product_id: int
    quantity: int
    total_price: float
    status: str
    created_at: str
    product_name: Optional[str] = None
    username: Optional[str] = None
