from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .app import ShelfWiseApp

DEFAULT_TOKEN = "token-admin"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="shelfwise")
    parser.add_argument("--data", type=Path, help="Path to a JSON state file")
    parser.add_argument("--token", default=DEFAULT_TOKEN, help="Development auth token")

    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("list-products")

    search = commands.add_parser("search")
    search.add_argument("query")
    search.add_argument("--include-discontinued", action="store_true")

    order = commands.add_parser("create-order")
    order.add_argument("product_id")
    order.add_argument("quantity", type=int)
    order.add_argument("--coupon-code")
    order.add_argument("--channel", default="web")

    commands.add_parser("my-orders")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    app = ShelfWiseApp.from_path(args.data) if args.data else ShelfWiseApp.in_memory()

    if args.command == "list-products":
        _print_json(app.list_products(args.token))
        return 0

    if args.command == "search":
        _print_json(
            app.search_products(
                args.token,
                args.query,
                include_discontinued=args.include_discontinued,
            )
        )
        return 0

    if args.command == "create-order":
        _print_json(
            app.create_order(
                args.token,
                [{"product_id": args.product_id, "quantity": args.quantity}],
                coupon_code=args.coupon_code,
                channel=args.channel,
            )
        )
        return 0

    if args.command == "my-orders":
        _print_json(app.list_my_orders(args.token))
        return 0

    parser.error(f"unsupported command: {args.command}")
    return 2


def _print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


if __name__ == "__main__":
    raise SystemExit(main())
