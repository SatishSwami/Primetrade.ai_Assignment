"""
Order placement logic layer.

Bridges validated user input → BinanceFuturesClient → formatted output.
Keeps the CLI layer thin and testable.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from bot.client import BinanceFuturesClient
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = logging.getLogger(__name__)


@dataclass
class OrderRequest:
    """Validated, ready-to-send order parameters."""
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: float | None = None
    stop_price: float | None = None
    time_in_force: str = "GTC"
    reduce_only: bool = False


@dataclass
class OrderResult:
    """Parsed order response for display."""
    order_id: int
    client_order_id: str
    symbol: str
    side: str
    order_type: str
    status: str
    quantity: float
    executed_qty: float
    avg_price: float
    raw: dict[str, Any]

    def display(self) -> str:
        """Return a human-friendly summary string."""
        lines = [
            "",
            "╔══════════════════════════════════════════════╗",
            "║           ORDER PLACED SUCCESSFULLY          ║",
            "╠══════════════════════════════════════════════╣",
            f"║  Order ID       : {self.order_id:<27}║",
            f"║  Symbol         : {self.symbol:<27}║",
            f"║  Side           : {self.side:<27}║",
            f"║  Type           : {self.order_type:<27}║",
            f"║  Status         : {self.status:<27}║",
            f"║  Quantity       : {self.quantity:<27}║",
            f"║  Executed Qty   : {self.executed_qty:<27}║",
            f"║  Avg Fill Price : {self.avg_price:<27}║",
            "╚══════════════════════════════════════════════╝",
        ]
        return "\n".join(lines)


def build_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
    time_in_force: str = "GTC",
    reduce_only: bool = False,
) -> OrderRequest:
    """
    Validate all inputs and return an OrderRequest.
    Raises ValueError on any invalid input.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_order_type = validate_order_type(order_type)
    v_quantity = validate_quantity(quantity)
    v_price = validate_price(price, v_order_type)
    v_stop_price = validate_stop_price(stop_price, v_order_type)

    return OrderRequest(
        symbol=v_symbol,
        side=v_side,
        order_type=v_order_type,
        quantity=v_quantity,
        price=v_price,
        stop_price=v_stop_price,
        time_in_force=time_in_force.upper(),
        reduce_only=reduce_only,
    )


def submit_order(client: BinanceFuturesClient, request: OrderRequest) -> OrderResult:
    """
    Send the order to Binance and return a parsed OrderResult.
    Propagates RuntimeError / ConnectionError from the client layer.
    """
    raw = client.place_order(
        symbol=request.symbol,
        side=request.side,
        order_type=request.order_type,
        quantity=request.quantity,
        price=request.price,
        stop_price=request.stop_price,
        time_in_force=request.time_in_force,
        reduce_only=request.reduce_only,
    )

    result = OrderResult(
        order_id=raw.get("orderId", 0),
        client_order_id=raw.get("clientOrderId", ""),
        symbol=raw.get("symbol", request.symbol),
        side=raw.get("side", request.side),
        order_type=raw.get("type", request.order_type),
        status=raw.get("status", "UNKNOWN"),
        quantity=float(raw.get("origQty", request.quantity)),
        executed_qty=float(raw.get("executedQty", 0)),
        avg_price=float(raw.get("avgPrice", 0) or raw.get("price", 0)),
        raw=raw,
    )

    logger.debug("OrderResult parsed | %s", result)
    return result


def print_order_summary(request: OrderRequest) -> None:
    """Print a formatted pre-submission summary."""
    print()
    print("┌──────────────────────────────────────────────┐")
    print("│              ORDER SUMMARY (PRE-SEND)        │")
    print("├──────────────────────────────────────────────┤")
    print(f"│  Symbol         : {request.symbol:<27}│")
    print(f"│  Side           : {request.side:<27}│")
    print(f"│  Order Type     : {request.order_type:<27}│")
    print(f"│  Quantity       : {request.quantity:<27}│")
    if request.price is not None:
        print(f"│  Limit Price    : {request.price:<27}│")
    if request.stop_price is not None:
        print(f"│  Stop Price     : {request.stop_price:<27}│")
    if request.order_type == "LIMIT":
        print(f"│  Time In Force  : {request.time_in_force:<27}│")
    print("└──────────────────────────────────────────────┘")


def format_order_summary(request: OrderRequest) -> str:
    """Return a formatted order summary string (without printing)."""
    lines = [
        "",
        "┌──────────────────────────────────────────────┐",
        "│              ORDER SUMMARY (PRE-SEND)        │",
        "├──────────────────────────────────────────────┤",
        f"│  Symbol         : {request.symbol:<27}│",
        f"│  Side           : {request.side:<27}│",
        f"│  Order Type     : {request.order_type:<27}│",
        f"│  Quantity       : {request.quantity:<27}│",
    ]
    if request.price is not None:
        lines.append(f"│  Limit Price    : {request.price:<27}│")
    if request.stop_price is not None:
        lines.append(f"│  Stop Price     : {request.stop_price:<27}│")
    if request.order_type == "LIMIT":
        lines.append(f"│  Time In Force  : {request.time_in_force:<27}│")
    lines.append("└──────────────────────────────────────────────┘")
    return "\n".join(lines)


def format_order_result(result: OrderResult) -> str:
    """Return the order result as a formatted string (without printing)."""
    return result.display()


def place_order(
    client: BinanceFuturesClient,
    req: OrderRequest,
    logger: logging.Logger | None = None,
) -> OrderResult:
    """
    Submit an order and return the result.
    This is a wrapper around submit_order that accepts a logger parameter.
    """
    if logger:
        logger.info("Submitting order | symbol=%s side=%s type=%s qty=%s",
                   req.symbol, req.side, req.order_type, req.quantity)
    return submit_order(client, req)
