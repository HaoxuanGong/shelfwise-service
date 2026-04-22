from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass(slots=True)
class Product:
    id: str
    name: str
    category: str
    price_cents: int
    stock: int
    tags: list[str] = field(default_factory=list)
    discontinued: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Product":
        discontinued = bool(data.get("discontinued", not data.get("is_active", True)))
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            category=str(data.get("category", "uncategorized")),
            price_cents=int(data["price_cents"]),
            stock=int(data.get("stock", 0)),
            tags=list(data.get("tags", [])),
            discontinued=discontinued,
            metadata=dict(data.get("metadata", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "price_cents": self.price_cents,
            "stock": self.stock,
            "tags": list(self.tags),
            "discontinued": self.discontinued,
            "metadata": dict(self.metadata),
        }


@dataclass(slots=True)
class OrderLine:
    product_id: str
    quantity: int
    unit_price_cents: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OrderLine":
        return cls(
            product_id=str(data["product_id"]),
            quantity=int(data["quantity"]),
            unit_price_cents=int(data["unit_price_cents"]),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_id": self.product_id,
            "quantity": self.quantity,
            "unit_price_cents": self.unit_price_cents,
        }


@dataclass(slots=True)
class Order:
    id: str
    user_id: str
    lines: list[OrderLine]
    status: str
    subtotal_cents: int
    discount_cents: int = 0
    tax_cents: int = 0
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    notes: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Order":
        return cls(
            id=str(data["id"]),
            user_id=str(data["user_id"]),
            lines=[OrderLine.from_dict(line) for line in data.get("lines", [])],
            status=str(data["status"]),
            subtotal_cents=int(data.get("subtotal_cents", 0)),
            discount_cents=int(data.get("discount_cents", 0)),
            tax_cents=int(data.get("tax_cents", 0)),
            created_at=str(data.get("created_at", utc_now_iso())),
            updated_at=str(data.get("updated_at", utc_now_iso())),
            notes=str(data.get("notes", "")),
        )

    @property
    def total_cents(self) -> int:
        return max(0, self.subtotal_cents - self.discount_cents + self.tax_cents)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "lines": [line.to_dict() for line in self.lines],
            "status": self.status,
            "subtotal_cents": self.subtotal_cents,
            "discount_cents": self.discount_cents,
            "tax_cents": self.tax_cents,
            "total_cents": self.total_cents,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "notes": self.notes,
        }


@dataclass(slots=True)
class Principal:
    id: str
    role: str
    display_name: str

    def is_admin(self) -> bool:
        return self.role == "admin"
