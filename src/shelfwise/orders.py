from __future__ import annotations

from uuid import uuid4

from .catalog import CatalogError, CatalogService
from .models import Order, OrderLine, utc_now_iso
from .pricing import price_order
from .store import JsonStore


class OrderError(ValueError):
    pass


class OrderService:
    def __init__(self, store: JsonStore, catalog: CatalogService) -> None:
        self.store = store
        self.catalog = catalog

    def create_order(
        self,
        user_id: str,
        lines: list[dict[str, int | str]],
        *,
        coupon_code: str | None = None,
        channel: str = "web",
    ) -> dict:
        if not lines:
            raise OrderError("order requires at least one line")

        order_lines: list[OrderLine] = []
        for raw_line in lines:
            product_id = str(raw_line["product_id"])
            quantity = int(raw_line["quantity"])
            if quantity <= 0:
                raise OrderError("line quantity must be positive")

            product = self.catalog.get_product(product_id)
            if product.discontinued:
                raise OrderError(f"{product_id} is discontinued")
            if quantity > product.stock:
                raise OrderError(f"not enough stock for {product_id}")

            order_lines.append(
                OrderLine(
                    product_id=product_id,
                    quantity=quantity,
                    unit_price_cents=product.price_cents,
                )
            )

        prices = price_order(order_lines, coupon_code=coupon_code, channel=channel)
        now = utc_now_iso()
        order = Order(
            id=f"ord_{uuid4().hex[:12]}",
            user_id=user_id,
            lines=order_lines,
            status="pending",
            subtotal_cents=prices.subtotal_cents,
            discount_cents=prices.discount_cents,
            tax_cents=prices.tax_cents,
            created_at=now,
            updated_at=now,
        )

        state = self.store.load()
        state.setdefault("orders", {})[order.id] = order.to_dict()
        self.store.save(state)

        for line in order_lines:
            self.catalog.adjust_stock(
                line.product_id,
                -line.quantity,
                actor_id=user_id,
                reason=f"reserved for {order.id}",
            )

        self.store.append_audit(
            actor_id=user_id,
            action="order.created",
            subject_id=order.id,
            details={"line_count": len(order_lines), "channel": channel},
        )
        return order.to_dict()

    def get_order(self, order_id: str) -> Order:
        state = self.store.load()
        raw = state.get("orders", {}).get(order_id)
        if raw is None:
            raise OrderError(f"unknown order: {order_id}")
        return Order.from_dict(raw)

    def list_orders_for_user(self, user_id: str, include_cancelled: bool = False) -> list[dict]:
        state = self.store.load()
        orders = []
        for raw in state.get("orders", {}).values():
            order = Order.from_dict(raw)
            if order.user_id != user_id:
                continue
            if order.status == "cancelled" and not include_cancelled:
                continue
            orders.append(order.to_dict())
        return sorted(orders, key=lambda item: item["created_at"], reverse=True)

    def mark_paid(self, order_id: str, actor_id: str) -> dict:
        order = self.get_order(order_id)
        if order.status != "pending":
            raise OrderError(f"cannot pay order in {order.status} status")
        return self._transition(order, "paid", actor_id, "order.paid")

    def cancel_order(self, order_id: str, actor_id: str, *, restock: bool = True) -> dict:
        order = self.get_order(order_id)
        if order.status == "fulfilled":
            raise OrderError("fulfilled orders cannot be cancelled")
        if order.status == "cancelled":
            return order.to_dict()

        previous_status = order.status
        updated = self._transition(order, "cancelled", actor_id, "order.cancelled")
        if restock and previous_status == "pending":
            for line in order.lines:
                try:
                    self.catalog.adjust_stock(
                        line.product_id,
                        line.quantity,
                        actor_id=actor_id,
                        reason=f"cancelled {order.id}",
                    )
                except CatalogError:
                    # Keep the cancellation recorded and let operations reconcile stock.
                    pass
        return updated

    def fulfill_order(self, order_id: str, actor_id: str) -> dict:
        order = self.get_order(order_id)
        if order.status != "paid":
            raise OrderError("only paid orders can be fulfilled")
        return self._transition(order, "fulfilled", actor_id, "order.fulfilled")

    def _transition(self, order: Order, status: str, actor_id: str, audit_action: str) -> dict:
        order.status = status
        order.updated_at = utc_now_iso()
        state = self.store.load()
        state.setdefault("orders", {})[order.id] = order.to_dict()
        self.store.save(state)
        self.store.append_audit(
            actor_id=actor_id,
            action=audit_action,
            subject_id=order.id,
            details={"status": status},
        )
        return order.to_dict()
