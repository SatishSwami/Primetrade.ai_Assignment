# 🤖 Binance Futures Testnet Trading Bot

A clean, well-structured Python CLI application for placing orders on the **Binance Futures USDT-M Testnet**. Built for the Primetrade.ai Python Developer Internship assignment.

---

## ✨ Features

| Feature | Details |
|---|---|
| **Order Types** | MARKET, LIMIT, STOP_MARKET *(bonus)*, STOP_LIMIT *(bonus)* |
| **Sides** | BUY and SELL |
| **Validation** | Full input validation with clear, human-readable error messages |
| **Logging** | Structured logs to file (DEBUG) + console (INFO) |
| **Error Handling** | API errors, network failures, and bad inputs all handled gracefully |
| **Structure** | Clean separation: client layer / order logic / validators / CLI |
| **Safety** | Confirmation prompt before submitting every order |

---

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST API client (signing, retries, logging)
│   ├── orders.py            # Order placement logic + response formatting
│   ├── validators.py        # Input validation helpers
│   └── logging_config.py   # File + console logger setup
├── logs/
│   ├── market_order_sample.log   # Sample MARKET order log
│   └── limit_order_sample.log    # Sample LIMIT order log
├── cli.py                   # CLI entry point (argparse)
├── .env.example             # Template for API credentials
├── requirements.txt
└── README.md
```

---

## 🚀 Setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/trading_bot.git
cd trading_bot
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate      # Linux/macOS
venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Register at https://testnet.binancefuture.com, generate API keys, then:

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> ⚠️ Never commit your `.env` file. It is already listed in `.gitignore`.

---

## 🖥️ How to Run

### General syntax

```bash
python cli.py --symbol <SYMBOL> --side <BUY|SELL> --type <ORDER_TYPE> --quantity <QTY> [--price <PRICE>] [--stop-price <STOP>]
```

### Examples

```bash
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Market SELL
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001

# Limit BUY
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 90000

# Limit SELL
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

# Stop-Market (bonus)
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

# Stop-Limit (bonus)
python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 --price 44000 --stop-price 44500
```

---

## 📋 CLI Arguments

| Argument | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. BTCUSDT, ETHUSDT) |
| `--side` | ✅ | BUY or SELL |
| `--type` | ✅ | MARKET, LIMIT, STOP_MARKET, STOP_LIMIT |
| `--quantity` | ✅ | Order quantity (e.g. 0.001) |
| `--price` | For LIMIT/STOP_LIMIT | Limit price |
| `--stop-price` | For STOP_MARKET/STOP_LIMIT | Stop trigger price |
| `--tif` | ❌ | GTC (default), IOC, FOK |
| `--log-dir` | ❌ | Log output directory (default: logs/) |

---

## 📊 Sample Output

```
┌─────────────────────────────────────────┐
│           ORDER REQUEST SUMMARY          │
├─────────────────────────────────────────┤
│  Symbol      : BTCUSDT                  │
│  Side        : BUY                      │
│  Order Type  : MARKET                   │
│  Quantity    : 0.001                    │
└─────────────────────────────────────────┘

  Confirm order? [y/N]: y

✅  ORDER PLACED SUCCESSFULLY
┌─────────────────────────────────────────┐
│           ORDER RESPONSE DETAILS        │
├─────────────────────────────────────────┤
│  Order ID         : 3951265498          │
│  Status           : FILLED              │
│  Executed Qty     : 0.001               │
│  Avg Price        : 93412.5000          │
└─────────────────────────────────────────┘
```

---

## 📝 Log Files

Logs are written to `logs/trading_bot_<timestamp>.log` automatically.

- **Console**: INFO and above
- **File**: DEBUG and above (includes full request/response bodies)

Sample logs are in `logs/`:
- `logs/market_order_sample.log`
- `logs/limit_order_sample.log`

---

## 🛠️ Architecture

```
cli.py
  ├── validators.py     — input validation, raises ValueError on bad input
  ├── client.py         — HMAC signing, HTTP session, retries, error normalisation
  ├── orders.py         — payload building, place_order(), response formatting
  └── logging_config.py — dual file+console logger setup
```

---

## ⚠️ Assumptions

1. **Testnet only** — base URL is hardcoded to `https://testnet.binancefuture.com`
2. **One-way mode** — orders use `BOTH` position side (hedge mode not enabled)
3. **Quantity precision** — quantities must respect the symbol's stepSize; adjust decimals if you get a precision error
4. **No position tracking** — this bot places orders only; it does not track P&L
5. **Credentials via `.env`** — set `BINANCE_API_KEY` and `BINANCE_API_SECRET` before running

---

## 📦 Dependencies

```
requests>=2.31.0       # HTTP client with retry support
urllib3>=2.0.0         # Retry strategy
python-dotenv>=1.0.0   # .env loading
```

No Binance SDK — all calls are direct REST with HMAC-SHA256 signing for full transparency.

---

*Built for the Primetrade.ai Python Developer Internship — April 2025*
