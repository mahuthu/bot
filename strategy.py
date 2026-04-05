# strategy.py
import config
from indicators import calculate_ema as EMA, calculate_rsi as RSI, calculate_adx, calculate_atr, calculate_volume_ma

def get_trading_signals(df):
    """
    Generate trading signals based on EMA crossover, ADX trend strength,
    Volume confirmation, and RSI momentum filtering.
    """
    signals = [None] * len(df)

    # 1. Core Indicators
    ema_short = EMA(df['close'], span=9)
    ema_long = EMA(df['close'], span=21)
    rsi = RSI(df['close'], period=config.RSI_PERIOD)

    # 2. Pro Filters
    adx = calculate_adx(df, period=14)
    vol_ma = calculate_volume_ma(df, period=20)
    volume = df['volume']

    # Loop through data to identify crossovers and filter them
    for i in range(1, len(df)):
        # Trend Strength and Volume must be present
        strong_trend = adx[i] > config.ADX_THRESHOLD
        high_volume = volume[i] > vol_ma[i]

        # LONG signal: EMA crossover UP + Strong Trend + High Volume + Not Overbought
        if (ema_short[i] > ema_long[i] and ema_short[i-1] <= ema_long[i-1] and
            strong_trend and high_volume and rsi[i] < config.RSI_LONG_MAX):
            signals[i] = 'LONG'

        # SHORT signal: EMA crossover DOWN + Strong Trend + High Volume + Not Oversold
        elif (ema_short[i] < ema_long[i] and ema_short[i-1] >= ema_long[i-1] and
              strong_trend and high_volume and rsi[i] > config.RSI_SHORT_MIN):
            signals[i] = 'SHORT'

    return signals

def check_signals(df):
    """Returns the latest trading signal."""
    signals = get_trading_signals(df)
    return signals[-1] if signals else None

def should_close_position(position_side, df):
    """Close position if an opposite signal is generated."""
    current_signal = check_signals(df)
    if position_side == 'LONG' and current_signal == 'SHORT':
        return True
    if position_side == 'SHORT' and current_signal == 'LONG':
        return True
    return False

def calculate_atr_stops(df, price, side):
    """
    Calculate dynamic Stop-Loss and Take-Profit prices using ATR.
    """
    atr = calculate_atr(df).iloc[-1]

    if side == 'LONG':
        stop_loss = price - (atr * config.ATR_SL_MULTIPLIER)
        take_profit = price + (atr * config.ATR_TP_MULTIPLIER)
    else:
        stop_loss = price + (atr * config.ATR_SL_MULTIPLIER)
        take_profit = price - (atr * config.ATR_TP_MULTIPLIER)

    return stop_loss, take_profit
