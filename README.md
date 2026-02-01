# Binance Futures Trading Bot

A comprehensive CLI-based trading bot for Binance USDT-M Futures with support for multiple order types, advanced trading strategies, and robust error handling.

## 📋 Features

### Core Orders (Mandatory)
- ✅ **Market Orders** - Instant execution at current market price
- ✅ **Limit Orders** - Place orders at specific price levels

### Advanced Orders (Bonus)
- ✅ **Stop-Limit Orders** - Trigger limit orders when stop price is hit
- ✅ **OCO Orders** - One-Cancels-the-Other (simultaneous take-profit and stop-loss)
- ✅ **TWAP Strategy** - Time-Weighted Average Price (split large orders over time)
- ✅ **Grid Trading** - Automated buy-low/sell-high within a price range

### Additional Features
- 🔒 Comprehensive input validation
- 📝 Structured logging with timestamps
- ⚡ Real-time error handling
- 🧪 Testnet support for safe testing
- 📊 Detailed execution reports

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd binance-bot

# Install dependencies
pip install -r requirements.txt
```

### 2. API Configuration

#### Get Binance API Keys
1. Visit [Binance API Management](https://www.binance.com/en/my/settings/api-management)
2. Create a new API key
3. **Important**: Enable "Futures" trading permission
4. Save your API Key and Secret Key securely

#### For Testnet (Recommended for Testing)
1. Visit [Binance Testnet](https://testnet.binancefuture.com/)
2. Generate testnet API keys
3. Use testnet for risk-free testing

#### Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env
```

Add your credentials to `.env`:
```bash
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
USE_TESTNET=True  # Set to False for real trading
```

### 3. Basic Usage

#### Unified CLI (Recommended)
The unified CLI provides a single interface for both MARKET and LIMIT orders:

```bash
# Market Order - Buy 0.01 BTC at current market price
python src/cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Market Order - Sell 0.1 ETH at current market price
python src/cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.1

# Limit Order - Buy 0.01 BTC at $50,000
python src/cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 50000

# Limit Order - Sell 0.1 ETH at $3,000
python src/cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3000
```

**Unified CLI Arguments:**
- `--symbol` - Trading pair (e.g., BTCUSDT, ETHUSDT) **[Required]**
- `--side` - Order side: BUY or SELL **[Required]**
- `--type` - Order type: MARKET or LIMIT **[Required]**
- `--quantity` - Order quantity **[Required]**
- `--price` - Limit price (required for LIMIT orders) **[Optional for MARKET]**

#### Individual Order Scripts
You can also use the individual order scripts for more specific control:

##### Market Orders
Execute instant buy/sell at current market price:

```bash
# Buy 0.01 BTC at market price
python src/market_orders.py BTCUSDT BUY 0.01

# Sell 0.1 ETH at market price
python src/market_orders.py ETHUSDT SELL 0.1
```

##### Limit Orders
Place orders at specific price points:

```bash
# Buy 0.01 BTC at $50,000
python src/limit_orders.py BTCUSDT BUY 0.01 50000

# Sell 0.1 ETH at $3,000 (Good Till Cancel)
python src/limit_orders.py ETHUSDT SELL 0.1 3000 GTC
```

## 📚 Advanced Strategies

### Stop-Limit Orders
Trigger a limit order when stop price is hit (stop-loss protection):

```bash
# SELL stop-limit for long position protection
# Triggers at 49000, places limit sell at 48500
python src/advanced/stop_limit.py BTCUSDT SELL 0.01 49000 48500

# BUY stop-limit for short position protection
# Triggers at 3100, places limit buy at 3110
python src/advanced/stop_limit.py ETHUSDT BUY 0.1 3100 3110
```

**Use Cases:**
- Stop-loss for long positions: `SELL` with stop_price < current_price
- Stop-loss for short positions: `BUY` with stop_price > current_price
- Breakout entry: `BUY` with stop_price > current_price

### OCO Orders (One-Cancels-the-Other)
Place take-profit and stop-loss orders simultaneously:

```bash
# Close long position with TP and SL
# Take profit at 52000, Stop loss at 48000/47500
python src/advanced/oco.py BTCUSDT SELL 0.01 52000 48000 47500

# Close short position with TP and SL
# Take profit at 2800, Stop loss at 3200/3210
python src/advanced/oco.py ETHUSDT BUY 0.1 2800 3200 3210
```

**Note:** Binance Futures doesn't have native OCO support. Both orders are placed independently, and you must manually cancel the other when one fills.

### TWAP (Time-Weighted Average Price)
Split large orders into smaller chunks to minimize market impact:

```bash
# Buy 1.0 BTC split into 10 orders over 5 minutes (300 seconds)
python src/advanced/twap.py BTCUSDT BUY 1.0 10 300

# Sell 5.0 ETH split into 20 orders over 10 minutes using limit orders
python src/advanced/twap.py ETHUSDT SELL 5.0 20 600 LIMIT
```

**Best Practices:**
- Use for large orders to avoid slippage
- Longer duration = less market impact
- More orders = smoother execution but higher fees

### Grid Trading
Automated buy-low/sell-high within a price range:

```bash
# Create 10 grid levels between $45,000-$55,000
# Each order trades 0.01 BTC
python src/advanced/grid.py BTCUSDT 45000 55000 10 0.01

# Create 20 grid levels between $2,800-$3,200
# Each order trades 0.1 ETH
python src/advanced/grid.py ETHUSDT 2800 3200 20 0.1
```

**Strategy:**
- Places BUY orders below current price
- Places SELL orders above current price
- Profits from price oscillation within range
- Best for ranging/sideways markets

## 📁 Project Structure

```
binance-bot/
├── src/
│   ├── cli.py                      # Unified CLI entry point (MARKET & LIMIT)
│   ├── config.py                   # API configuration
│   ├── binance_client.py           # API client with authentication
│   ├── market_orders.py            # Market order execution
│   ├── limit_orders.py             # Limit order execution
│   ├── utils/
│   │   ├── validator.py            # Input validation
│   │   └── logger.py               # Logging system
│   └── advanced/
│       ├── stop_limit_orders.py    # Stop-limit orders
│       ├── oco_orders.py           # OCO orders
│       ├── twap_strategy.py        # TWAP strategy
│       └── grid_trading.py         # Grid trading
├── bot.log                         # Execution logs
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment template
├── .env                            # Your credentials (not in git)
└── README.md                       # This file
```

## 🔒 Security Best Practices

1. **Never commit `.env` file** - It contains sensitive API keys
2. **Use testnet first** - Test strategies without risking real funds
3. **Restrict API permissions** - Only enable necessary permissions
4. **Enable IP whitelist** - Restrict API access to known IPs
5. **Use stop-losses** - Always protect your positions
6. **Monitor bot.log** - Review logs regularly for issues

## 📊 Logging

All bot activities are logged to `bot.log` with structured formatting:

```
2025-01-02 10:30:15 - BinanceBot - INFO - ORDER PLACED - type=MARKET, symbol=BTCUSDT, side=BUY, quantity=0.01
2025-01-02 10:30:16 - BinanceBot - INFO - ORDER EXECUTED - Symbol: BTCUSDT, Side: BUY, Quantity: 0.01, Price: 50123.45, OrderID: 12345678
```

Log levels:
- `INFO` - Normal operations
- `WARNING` - Important notices
- `ERROR` - Errors with recovery
- `CRITICAL` - Fatal errors

## ⚠️ Common Issues & Solutions

### "API credentials not found"
**Solution:** Ensure `.env` file exists with valid API keys

### "Invalid symbol" error
**Solution:** Use USDT-M futures symbols (e.g., BTCUSDT, ETHUSDT, not BTC or ETH)

### "Insufficient balance" error
**Solution:** Check account balance on Binance or testnet

### "Signature verification failed"
**Solution:** Check API key/secret are correct and have futures permissions

### Orders not filling
**Solution:** Check if price is realistic for limit orders, use market orders for guaranteed execution

## 🧪 Testing

### Using Testnet

```bash
# Ensure USE_TESTNET=True in .env
python src/market_orders.py BTCUSDT BUY 0.01
```

### Check Account Balance

```python
from binance_client import BinanceClient
client = BinanceClient()
balance = client.get_balance()
print(balance)
```

### Monitor Open Orders

```python
from binance_client import BinanceClient
client = BinanceClient()
orders = client.get_open_orders('BTCUSDT')
print(orders)
```

## 📖 API Reference

### Unified CLI (Recommended)

The unified CLI provides a single interface for both MARKET and LIMIT orders:

```bash
# Market Order
python src/cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit Order
python src/cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 50000
```

### Core Functions

#### Market Orders
```python
executor = MarketOrderExecutor()
executor.execute(symbol='BTCUSDT', side='BUY', quantity=0.01)
```

#### Limit Orders
```python
executor = LimitOrderExecutor()
executor.execute(symbol='BTCUSDT', side='BUY', quantity=0.01, price=50000)
```

#### Stop-Limit Orders
```python
executor = StopLimitOrderExecutor()
executor.execute(symbol='BTCUSDT', side='SELL', quantity=0.01, 
                stop_price=49000, limit_price=48500)
```