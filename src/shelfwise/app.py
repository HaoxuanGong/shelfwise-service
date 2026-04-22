from __future__ import annotations

from pathlib import Path
from typing import Any

from .auth import AuthService
from .catalog import CatalogService
from .orders import OrderService
from .store import JsonStore


class ShelfWiseApp:
    def __init__(self, store: JsonStore, auth: AuthService | None = None) -> None:
        self.store = store
        self.auth = auth or AuthService()
        self.catalog = CatalogService(store)
        self.orders = OrderService(store, self.catalog)

    @classmethod
    def in_memory(cls) -> "ShelfWiseApp":
        return cls(JsonStore.in_memory())

    @classmethod
    def from_path(cls, path: str | Path) -> "ShelfWiseApp":
        return cls(JsonStore(path))

    def list_products(self, token: str, include_discontinued: bool = False) -> list[dict[str, Any]]:
        self.auth.authenticate(token)
        return self.catalog.list_products(include_discontinued=include_discontinued)

    def search_products(self, token: str, query: str, include_discontinued: bool = False) -> list[dict]:
        self.auth.authenticate(token)
        return self.catalog.search_products(query, include_discontinued=include_discontinued)

    def upsert_product(self, token: str, product: dict[str, Any]) -> dict[str, Any]:
        principal = self.auth.authenticate(token)
        self.auth.require_role(principal, "ops")
        return self.catalog.upsert_product(product, actor_id=principal.id)

    def create_order(
        self,
        token: str,
        lines: list[dict[str, int | str]],
        *,
        coupon_code: str | None = None,
        channel: str = "web",
    ) -> dict:
        principal = self.auth.authenticate(token)
        return self.orders.create_order(
            principal.id,
            lines,
            coupon_code=coupon_code,
            channel=channel,
        )

    def list_my_orders(self, token: str, include_cancelled: bool = False) -> list[dict]:
        principal = self.auth.authenticate(token)
        return self.orders.list_orders_for_user(principal.id, include_cancelled=include_cancelled)

    def mark_paid(self, token: str, order_id: str) -> dict:
        principal = self.auth.authenticate(token)
        self.auth.require_role(principal, "ops")
        return self.orders.mark_paid(order_id, actor_id=principal.id)

    def cancel_order(self, token: str, order_id: str) -> dict:
        principal = self.auth.authenticate(token)
        order = self.orders.get_order(order_id)
        if not self.auth.can_access_order(principal, order.user_id):
            raise PermissionError("cannot cancel another user's order")
        return self.orders.cancel_order(order_id, actor_id=principal.id)

    def fulfill_order(self, token: str, order_id: str) -> dict:
        principal = self.auth.authenticate(token)
        self.auth.require_role(principal, "ops")
        return self.orders.fulfill_order(order_id, actor_id=principal.id)

    def handle(self, token: str, action: str, payload: dict[str, Any]) -> Any:
        """Command dispatcher for CLI commands, tests, and future adapters."""

        if action == "products.list":
            return self.list_products(
                token,
                include_discontinued=bool(payload.get("include_discontinued", False)),
            )
        if action == "products.search":
            return self.search_products(
                token,
                query=str(payload.get("query", "")),
                include_discontinued=bool(payload.get("include_discontinued", False)),
            )
        if action == "products.upsert":
            return self.upsert_product(token, dict(payload["product"]))
        if action == "orders.create":
            return self.create_order(
                token,
                list(payload["lines"]),
                coupon_code=payload.get("coupon_code"),
                channel=str(payload.get("channel", "web")),
            )
        if action == "orders.mine":
            return self.list_my_orders(
                token,
                include_cancelled=bool(payload.get("include_cancelled", False)),
            )
        if action == "orders.pay":
            return self.mark_paid(token, str(payload["order_id"]))
        if action == "orders.cancel":
            return self.cancel_order(token, str(payload["order_id"]))
        if action == "orders.fulfill":
            return self.fulfill_order(token, str(payload["order_id"]))
        raise ValueError(f"unknown action: {action}")
