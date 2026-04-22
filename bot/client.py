"""
Binance Futures REST API client wrapper.

Handles:
  - HMAC-SHA256 request signing
  - Timestamp synchronisation
  - Structured logging of every request / response / error
  - Retry on transient network errors
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
import urllib.parse
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

BASE_URL = "https://testnet.binancefuture.com"

# Retry on connection errors and 5xx server errors (not on 4xx – those are our fault)
_RETRY_STRATEGY = Retry(
    total=3,
    backoff_factor=0.5,
    status_forcelist=[500, 502, 503, 504],
    allowed_methods=["GET", "POST", "DELETE"],
)


def _build_session() -> requests.Session:
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=_RETRY_STRATEGY)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API.

    Usage::

        client = BinanceFuturesClient(api_key="...", api_secret="...")
        response = client.place_order(symbol="BTCUSDT", side="BUY",
                                      order_type="MARKET", quantity=0.001)
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL, logger: logging.Logger | None = None) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._session = _build_session()
        self._session.headers.update(
            {"X-MBX-APIKEY": self._api_key, "Content-Type": "application/x-www-form-urlencoded"}
        )
        logger.info("BinanceFuturesClient initialised | base_url=%s", self._base_url)

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        """Add timestamp + HMAC-SHA256 signature to params dict."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urllib.parse.urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _post(self, endpoint: str, params: dict[str, Any]) -> dict[str, Any]:
        """Sign and POST to the given endpoint; log request & response."""
        signed_params = self._sign(params)
        url = f"{self._base_url}{endpoint}"

        # Log request (mask secret values)
        safe_params = {k: v for k, v in signed_params.items() if k != "signature"}
        logger.debug("POST %s | params=%s", url, safe_params)

        try:
            response = self._session.post(url, data=signed_params, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on POST %s | %s", url, exc)
            raise ConnectionError(
                f"Could not reach Binance API at {url}. Check your internet connection."
            ) from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Timeout on POST %s | %s", url, exc)
            raise TimeoutError("Request to Binance API timed out. Try again.") from exc

        logger.debug("Response HTTP %s | body=%s", response.status_code, response.text)

        data: dict = response.json()

        if not response.ok:
            code = data.get("code", response.status_code)
            msg = data.get("msg", response.text)
            logger.error("API error | HTTP %s | code=%s | msg=%s", response.status_code, code, msg)
            raise RuntimeError(f"Binance API error (code={code}): {msg}")

        return data

    def _get(self, endpoint: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Unsigned GET request (used for server time, exchange info)."""
        url = f"{self._base_url}{endpoint}"
        logger.debug("GET %s | params=%s", url, params)
        try:
            response = self._session.get(url, params=params or {}, timeout=10)
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error on GET %s | %s", url, exc)
            raise ConnectionError(f"Could not reach {url}.") from exc

        logger.debug("Response HTTP %s | body=%s", response.status_code, response.text[:500])
        response.raise_for_status()
        return response.json()

    # ── Public API ────────────────────────────────────────────────────────────

    def get_server_time(self) -> int:
        """Return Binance server time (ms since epoch)."""
        data = self._get("/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        """Return exchange info (optionally filtered by symbol)."""
        params = {"symbol": symbol} if symbol else {}
        return self._get("/fapi/v1/exchangeInfo", params)

    def get_account_info(self) -> dict:
        """Return futures account info."""
        return self._post("/fapi/v2/account", {})

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> dict[str, Any]:
        """
        Place a new futures order.

        Args:
            symbol:        Trading pair, e.g. 'BTCUSDT'.
            side:          'BUY' or 'SELL'.
            order_type:    'MARKET', 'LIMIT', or 'STOP_MARKET'.
            quantity:      Order quantity (base asset).
            price:         Limit price (required for LIMIT orders).
            stop_price:    Stop trigger price (required for STOP_MARKET).
            time_in_force: 'GTC', 'IOC', or 'FOK' (only for LIMIT).
            reduce_only:   If True, order can only reduce position size.

        Returns:
            Raw Binance API response dict.
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stop_price is required for STOP_MARKET orders.")
            params["stopPrice"] = stop_price

        if reduce_only:
            params["reduceOnly"] = "true"

        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )

        result = self._post("/fapi/v1/order", params)
        logger.info(
            "Order placed successfully | orderId=%s status=%s",
            result.get("orderId"), result.get("status"),
        )
        return result


# Alias for backward compatibility
BinanceClient = BinanceFuturesClient
