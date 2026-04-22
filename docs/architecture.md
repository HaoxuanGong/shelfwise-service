# Architecture

ShelfWise is organized around a small application facade and focused domain
services.

## Components

- `ShelfWiseApp` exposes operations used by CLI commands, tests, and future
  transport adapters.
- `AuthService` authenticates development tokens and checks roles.
- `CatalogService` owns product lookup, search, updates, and stock changes.
- `OrderService` owns order creation and status transitions.
- `JsonStore` persists the full application state as one JSON document.
- `pricing` contains tax and discount calculations.

## State Shape

The JSON document uses this top-level structure:

```json
{
  "schema_version": 2,
  "products": {},
  "orders": {},
  "audit_log": []
}
```

Products and orders are keyed by id. The audit log records changes performed
through service methods.

## Order Flow

1. A customer creates an order with one or more product lines.
2. Product availability is checked.
3. A pending order is stored.
4. Stock is reserved by decrementing product stock.
5. Operations records payment.
6. Operations fulfills the paid order.

Pending orders can be cancelled and their stock is returned.
