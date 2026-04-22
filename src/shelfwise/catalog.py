from __future__ import annotations

from copy import deepcopy
from typing import Any

from .cache import TTLCache
from .models import Product
from .store import JsonStore


class CatalogError(ValueError):
    pass


class CatalogService:
    def __init__(self, store: JsonStore) -> None:
        self.store = store
        self._snapshot_cache: TTLCache[list[dict[str, Any]]] = TTLCache(ttl_seconds=10.0)

    def list_products(self, include_discontinued: bool = False) -> list[dict[str, Any]]:
        cache_key = f"products:{include_discontinued}"
        cached = self._snapshot_cache.get(cache_key)
        if cached is not None:
            return deepcopy(cached)

        state = self.store.load()
        products = [Product.from_dict(item).to_dict() for item in state.get("products", {}).values()]
        if not include_discontinued:
            products = [item for item in products if not item["discontinued"]]
        products.sort(key=lambda item: (item["category"], item["name"]))
        self._snapshot_cache.set(cache_key, products)
        return deepcopy(products)

    def get_product(self, product_id: str) -> Product:
        state = self.store.load()
        raw = state.get("products", {}).get(product_id)
        if raw is None:
            raise CatalogError(f"unknown product: {product_id}")
        return Product.from_dict(raw)

    def search_products(
        self,
        query: str,
        *,
        include_discontinued: bool = False,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        normalized = query.strip().lower()
        if not normalized:
            return self.list_products(include_discontinued=include_discontinued)[:limit]

        results = []
        for item in self.list_products(include_discontinued=include_discontinued):
            haystack = " ".join(
                [
                    item["id"],
                    item["name"],
                    item["category"],
                    " ".join(item.get("tags", [])),
                ]
            ).lower()
            if normalized in haystack:
                score = 0
                if item["id"].lower() == normalized:
                    score += 50
                if item["name"].lower().startswith(normalized):
                    score += 25
                if normalized in item["category"].lower():
                    score += 5
                results.append((score, item))

        results.sort(key=lambda pair: (-pair[0], pair[1]["name"]))
        return [item for _, item in results[:limit]]

    def upsert_product(self, product_data: dict[str, Any], actor_id: str) -> dict[str, Any]:
        product = Product.from_dict(product_data)
        self._validate_product(product)

        state = self.store.load()
        existed = product.id in state.setdefault("products", {})
        state["products"][product.id] = product.to_dict()
        self.store.save(state)
        self._snapshot_cache.clear()
        self.store.append_audit(
            actor_id=actor_id,
            action="product.updated" if existed else "product.created",
            subject_id=product.id,
            details={"stock": product.stock, "discontinued": product.discontinued},
        )
        return product.to_dict()

    def adjust_stock(self, product_id: str, delta: int, actor_id: str, reason: str) -> dict[str, Any]:
        state = self.store.load()
        product = self.get_product(product_id)
        product.stock += delta
        if product.stock < 0:
            raise CatalogError(f"not enough stock for {product_id}")

        state["products"][product_id] = product.to_dict()
        self.store.save(state)
        self._snapshot_cache.clear()
        self.store.append_audit(
            actor_id=actor_id,
            action="stock.adjusted",
            subject_id=product_id,
            details={"delta": delta, "reason": reason, "stock": product.stock},
        )
        return product.to_dict()

    def _validate_product(self, product: Product) -> None:
        if not product.id:
            raise CatalogError("product id is required")
        if product.price_cents < 0:
            raise CatalogError("price cannot be negative")
        if product.stock < 0:
            raise CatalogError("stock cannot be negative")
        # TODO: Decide whether import jobs should normalize mixed-case ids or
        # reject them before they reach the catalog service.
