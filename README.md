# ShelfWise Service

ShelfWise Service is a small Python backend for office pantry inventory and
order management. It tracks products, stock counts, customer orders, pricing,
and a lightweight audit log stored in a JSON document.

The project currently uses only the Python standard library. It is designed as
a domain layer that can later be placed behind an HTTP API, scheduled import
job, or a more durable storage adapter.

## Quick Start

```bash
python -m unittest discover
```

For a quick local check:

```powershell
$env:PYTHONPATH = "src"
python -m shelfwise.cli list-products
python -m shelfwise.cli search oat
```

## Project Layout

- `src/shelfwise/`: application and domain services
- `tests/`: unit tests and fixture data
- `docs/`: architecture and operations notes

## Domain Summary

ShelfWise keeps a small catalog of pantry products. Customers create orders
from catalog items, stock is reserved when an order is created, and pending
orders release their reserved stock if cancelled.

Supported order statuses:

- `pending`: created but not paid
- `paid`: payment recorded
- `cancelled`: closed without fulfillment
- `fulfilled`: packed by operations

## Example

```python
from shelfwise.app import ShelfWiseApp

app = ShelfWiseApp.in_memory()
order = app.create_order(
    token="token-user-1",
    lines=[{"product_id": "coffee-beans", "quantity": 2}],
)
print(order["status"])
```

## Development Notes

The JSON store is suitable for local development, demos, and low-volume
internal deployments. Higher-volume deployments should move persistence behind
a transactional storage adapter.

Role checks are implemented in the application facade. If an HTTP adapter is
added, keep transport concerns such as status codes and response envelopes out
of the domain services.
