import os
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# Binance API keys for authentication
BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
BINANCE_API_SECRET = os.getenv('BINANCE_API_SECRET')

# Telegram bot credentials for sending notifications
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

# Trading parameters

# Trading pair symbol (e.g. BTCUSDT, ETHUSDT)
SYMBOL = 'BTCUSDT'

# Timeframe for candle data (e.g. 1m, 5m, 1h)
TIMEFRAME = '1h'

# Leverage level for futures trading
LEVERAGE = 3

# Fraction of account balance to use per trade (e.g. 0.1 = 10%)
POSITION_SIZE_FRACTION = 0.1

# --- PRO UPGRADE SETTINGS ---
# ADX Threshold: Only trade if trend strength is above this value (typically 20-25)
ADX_THRESHOLD = 25

# ATR Multipliers for Dynamic Stop-Loss and Take-Profit
# SL = entry +/- (ATR * ATR_SL_MULTIPLIER)
ATR_SL_MULTIPLIER = 2.0
# TP = entry +/- (ATR * ATR_TP_MULTIPLIER)
ATR_TP_MULTIPLIER = 4.0

# Stricter RSI thresholds for momentum filtering
RSI_LONG_MAX = 50  # Only LONG if RSI < 50 (not overbought)
RSI_SHORT_MIN = 50 # Only SHORT if RSI > 50 (not oversold)

# Trailing Stop Settings
TRAILING_STOP_ACTIVATION_PCT = 0.01 # Start trailing when profit reaches 1%
TRAILING_STOP_DISTANCE_ATR = 1.5    # Keep stop at 1.5 * ATR distance
# ----------------------------

# RSI indicator period
RSI_PERIOD = 14


# EMA indicator periods for trend confirmation
EMA_SHORT_PERIOD = 9
EMA_LONG_PERIOD = 21

# Maximum daily loss limit as a percentage of starting balance (e.g. 0.05 = 5%)
DAILY_LOSS_LIMIT_PERCENT = 0.05

# Comments:
# - API keys must be set in environment variables named BINANCE_API_KEY and BINANCE_API_SECRET
# - Telegram credentials must be set in TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID
# - Adjust trading parameters as needed before running the bot
