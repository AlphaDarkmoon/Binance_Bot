# Binance Futures Testnet Trading Bot

Simple CLI tool for placing orders on Binance Futures Testnet. Built for a coding assignment/internship project.

## What it does

- Places market and limit orders on Binance Futures testnet
- Works in interactive mode (asks you for inputs) or CLI mode (pass everything as args)
- Validates inputs before sending
- Retries on network errors
- Logs everything to file + console

**Important:** This only works with TESTNET. Don't even think about using mainnet keys - it'll reject them.

## Setup

### Install deps

```bash
pip install -r requirements.txt
```

### Get testnet API keys

1. Go to https://testnet.binancefuture.com/
2. Login with GitHub or Google
3. Generate API keys
4. Save them somewhere

### Configure

Create a `.env` file:

```bash
cp .env.example .env
```

Edit it and add your keys:

```
BINANCE_API_KEY=your_key_here
BINANCE_SECRET_KEY=your_secret_here
```

## Usage

### Interactive mode (easiest)

Just run it without args and it'll ask you what you want:

```bash
python bot.py
```

### CLI mode

Pass everything as arguments:

```bash
# Market order
python bot.py --type market --symbol BTCUSDT --side buy --quantity 0.003

# Limit order
python bot.py --type limit --symbol ETHUSDT --side sell --quantity 0.05 --price 2200

# Limit with IOC
python bot.py --type limit --symbol BTCUSDT --side buy --quantity 0.003 --price 40000 --tif IOC
```

### Testing without sending real orders

```bash
# Dry run - just validates and shows what would be sent
python bot.py --type market --symbol BTCUSDT --side buy --quantity 0.003 --dry-run

# Simulate - returns fake response without hitting API
python bot.py --type market --symbol BTCUSDT --side buy --quantity 0.003 --simulate-fill
```

### Debug logging

```bash
python bot.py --log-level DEBUG --type market --symbol BTCUSDT --side buy --quantity 0.003
```

## Important stuff

### Minimum order size

Binance requires **$100 minimum notional value** (quantity × price ≥ $100).

Examples:
- BTCUSDT at $43k: need at least 0.0024 BTC → use 0.003 to be safe
- ETHUSDT at $2.2k: need at least 0.046 ETH → use 0.05 to be safe

If you try to place an order that's too small, you'll get an error about notional value.

### Testnet only

The bot is hardcoded to reject mainnet. If you try `testnet=False` it'll throw an error. This is intentional.

## Files

- `bot.py` - main CLI script
- `basic_bot.py` - bot class that talks to Binance API
- `config.py` - validation functions and constants
- `logger_setup.py` - logging config
- `requirements.txt` - dependencies
- `.env.example` - example env file

## Logging

Logs go to `logs/bot.log` (created automatically). Console shows INFO and above, file gets everything including DEBUG.

Log files rotate at 5MB, keeps 5 backups.

## Common errors

**"API credentials not found"**
→ Make sure your `.env` file exists and has the right keys

**"Order's notional must be no smaller than 100"**
→ Your order is too small, increase quantity

**"Invalid symbol"**
→ Use format like BTCUSDT, ETHUSDT (no slashes)

**"Only testnet mode supported"**
→ Don't try using mainnet, it won't work

## Dependencies

- python-binance - API library (optional, has REST fallback)
- python-dotenv - for .env files
- requests - HTTP client

## Notes

This was built for an internship assignment. It's testnet only by design. The code is pretty straightforward - just reads inputs, validates them, and calls the Binance API.

If the python-binance library isn't installed or fails to import, it automatically falls back to making raw REST calls. Should work either way.

Logs include correlation IDs so you can trace requests if something goes wrong.
