"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
    # Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

    # Stop-Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 45000

    # Stop-Limit SELL
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 --price 44000 --stop-price 44500
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceClient
from bot.logging_config import setup_logger
from bot.orders import OrderRequest, format_order_result, format_order_summary, place_order
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

# Load environment variables from .env if present
load_dotenv()


def build_parser() -> argparse.ArgumentParser:
    """Construct and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot — place MARKET, LIMIT, and STOP orders.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  # Market BUY order
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL order  
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

  # Stop-Market order (bonus)
  python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 45000

  # Stop-Limit order (bonus)
  python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 --price 44000 --stop-price 44500
        """,
    )

    parser.add_argument(
        "--symbol",
        required=True,
        help="Trading pair symbol (e.g. BTCUSDT, ETHUSDT)",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"],
        type=str.upper,
        help="Order type: MARKET, LIMIT, STOP_MARKET, or STOP_LIMIT",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        help="Order quantity (e.g. 0.001 for BTC)",
    )
    parser.add_argument(
        "--price",
        default=None,
        help="Limit price — required for LIMIT and STOP_LIMIT orders",
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        help="Stop/trigger price — required for STOP_MARKET and STOP_LIMIT orders",
    )
    parser.add_argument(
        "--tif",
        dest="time_in_force",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    parser.add_argument(
        "--log-dir",
        default="logs",
        help="Directory for log files (default: logs/)",
    )

    return parser


def load_credentials() -> tuple[str, str]:
    """
    Load API credentials from environment variables.

    Looks for:
        BINANCE_API_KEY
        BINANCE_API_SECRET

    Returns:
        (api_key, api_secret) tuple.

    Raises:
        SystemExit: If either credential is missing.
    """
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n❌  Missing API credentials.\n"
            "    Set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file\n"
            "    or as environment variables before running the bot.\n"
        )
        sys.exit(1)

    return api_key, api_secret


def main() -> None:
    """Main entry point: parse args → validate → place order → print result."""
    parser = build_parser()
    args = parser.parse_args()

    # ── Logging setup ────────────────────────────────────────────────────────
    logger = setup_logger(log_dir=args.log_dir)

    logger.info(
        "Bot started | symbol=%s | side=%s | type=%s | qty=%s",
        args.symbol,
        args.side,
        args.order_type,
        args.quantity,
    )

    # ── Validate inputs ──────────────────────────────────────────────────────
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"\n❌  Validation Error: {exc}\n")
        sys.exit(1)

    # ── Build order request ──────────────────────────────────────────────────
    req = OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
        time_in_force=args.time_in_force,
    )

    # ── Print order summary ──────────────────────────────────────────────────
    summary = format_order_summary(req)
    print(f"\n{summary}")
    logger.info("Order request summary printed to console.")

    # ── Confirm before sending (safety prompt) ───────────────────────────────
    try:
        confirm = input("\n  Confirm order? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\n  Cancelled.")
        sys.exit(0)

    if confirm not in ("y", "yes"):
        print("  Order cancelled by user.\n")
        logger.info("Order cancelled by user at confirmation prompt.")
        sys.exit(0)

    # ── Load credentials and create client ───────────────────────────────────
    api_key, api_secret = load_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret, logger=logger)

    # ── Place the order ──────────────────────────────────────────────────────
    result = place_order(client=client, req=req, logger=logger)

    # ── Print result ─────────────────────────────────────────────────────────
    print(format_order_result(result))

    if result.success:
        logger.info("Session complete — order id: %s", result.order_id)
        sys.exit(0)
    else:
        logger.error("Session ended with order failure.")
        sys.exit(1)


if __name__ == "__main__":
    main()
