import time
import signal
import sys

# Import trading modules
import config
import executor
import indicators
import risk
import strategy
from executor import BinanceFuturesExecutor
from risk import RiskManager
from logger import BotLogger, TelegramNotifier

# Flag to control the main loop
running = True

# Signal handler for graceful shutdown
def signal_handler(sig, frame):
    global running
    print('\nGraceful shutdown initiated...')
    running = False

# Register signal handler
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Initial setup
bot_executor = BinanceFuturesExecutor(config.BINANCE_API_KEY, config.BINANCE_API_SECRET)
risk_manager = RiskManager(
    usdt_balance=bot_executor.get_balance(),
    daily_loss_limit_percent=config.DAILY_LOSS_LIMIT_PERCENT
)
risk_manager.set_position_size_fraction(config.POSITION_SIZE_FRACTION)
risk_manager.set_leverage(config.LEVERAGE)

bot_logger = BotLogger()
notifier = TelegramNotifier()

print(f"Pro Bot initialized. Symbol: {config.SYMBOL}, Leverage: {config.LEVERAGE}x")
notifier.send_message(f"🚀 Pro Bot Started\nSymbol: {config.SYMBOL}\nLeverage: {config.LEVERAGE}x")

# State variables
open_position = None
entry_price = 0.0
current_sl = 0.0
last_signal_check_time = 0
last_status_print_time = 0

while running:
    current_time = time.time()

    # 1. Signal Check Loop (Every 5 Minutes)
    if current_time - last_signal_check_time >= 300:
        last_signal_check_time = current_time

        df = bot_executor.get_historical_data()
        price = bot_executor.get_current_price()

        # Log the signal check
        bot_logger.log("SIGNAL_CHECK", config.SYMBOL, price, message="Checking for crossover and filters")

        if risk_manager.is_daily_loss_limit_reached():
            print("Daily loss limit reached. Sleeping...")
        else:
            signal_type = strategy.check_signals(df)

            if open_position is None and signal_type:
                # Pro Upgrade: Dynamic SL/TP based on ATR
                sl, tp = strategy.calculate_atr_stops(df, price, signal_type)

                pos_size_usdt = risk_manager.calculate_position_size()
                quantity = pos_size_usdt / price

                # Open position
                open_position = bot_executor.open_position(signal_type, price, quantity)
                entry_price = price
                current_sl = sl

                msg = f"✅ {signal_type} Entered\nPrice: {price:.2f}\nSL: {sl:.2f}\nTP: {tp:.2f}"
                print(msg)
                notifier.send_message(msg)
                bot_logger.log("TRADE_OPEN", config.SYMBOL, price, signal_type, quantity, msg)

            elif open_position is not None:
                # Check for strategy reversal
                if strategy.should_close_position(open_position.get('side', 'LONG'), df):
                    bot_executor.close_position(open_position, price)
                    msg = f"🔄 Position Closed by Signal\nPrice: {price:.2f}"
                    print(msg)
                    notifier.send_message(msg)
                    bot_logger.log("TRADE_CLOSE", config.SYMBOL, price, message="Signal reversal")
                    open_position = None
                    entry_price = 0.0

    # 2. Trailing Stop Logic (Check every loop)
    if open_position is not None:
        price = bot_executor.get_current_price()
        df = bot_executor.get_historical_data(limit=20)
        atr = indicators.calculate_atr(df).iloc[-1]

        # Only trail if we are in profit by the activation percentage
        profit_pct = (price - entry_price) / entry_price if open_position.get('side') == 'BUY' else (entry_price - price) / entry_price

        if profit_pct >= config.TRAILING_STOP_ACTIVATION_PCT:
            # Calculate new trailing stop based on ATR
            if open_position.get('side') == 'BUY':
                new_sl = price - (atr * config.TRAILING_STOP_DISTANCE_ATR)
                if new_sl > current_sl:
                    bot_executor.modify_stop_loss(config.SYMBOL, new_sl)
                    current_sl = new_sl
                    bot_logger.log("TRAILING_STOP", config.SYMBOL, price, message=f"SL moved up to {new_sl:.2f}")
            else:
                new_sl = price + (atr * config.TRAILING_STOP_DISTANCE_ATR)
                if new_sl < current_sl or current_sl == 0:
                    bot_executor.modify_stop_loss(config.SYMBOL, new_sl)
                    current_sl = new_sl
                    bot_logger.log("TRAILING_STOP", config.SYMBOL, price, message=f"SL moved down to {new_sl:.2f}")

    # 3. Live Status Print (Every 60 Seconds)
    if current_time - last_status_print_time >= 60:
        last_status_print_time = current_time
        price = bot_executor.get_current_price()
        df = bot_executor.get_historical_data(limit=30)

        ema_s = indicators.calculate_ema(df['close'], config.EMA_SHORT_PERIOD).iloc[-1]
        ema_l = indicators.calculate_ema(df['close'], config.EMA_LONG_PERIOD).iloc[-1]
        rsi = indicators.calculate_rsi(df['close'], config.RSI_PERIOD).iloc[-1]
        adx = indicators.calculate_adx(df).iloc[-1]

        pos_str = "LONG" if open_position and open_position.get('side') == 'BUY' else \
                  "SHORT" if open_position and open_position.get('side') == 'SELL' else "None"

        print(f"Live: Price={price:.2f} | EMA S/L={ema_s:.2f}/{ema_l:.2f} | RSI={rsi:.2f} | ADX={adx:.2f} | Pos={pos_str}")

    time.sleep(1)

bot_executor.disconnect()
print("Program terminated.")
