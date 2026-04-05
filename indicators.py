import numpy as np
import pandas as pd

def calculate_ema(prices: pd.Series, span: int) -> pd.Series:
    """Calculate the Exponential Moving Average (EMA)."""
    return prices.ewm(span=span, adjust=False).mean()

def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """Calculate the Relative Strength Index (RSI)."""
    delta = prices.diff(1)
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()

    avg_gain = avg_gain.combine_first(gain.ewm(alpha=1/period, adjust=False).mean())
    avg_loss = avg_loss.combine_first(loss.ewm(alpha=1/period, adjust=False).mean())

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(100)

def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate the Average True Range (ATR) for volatility-based stops.
    ATR = Moving Average of True Range (TR)
    """
    high = df['high']
    low = df['low']
    close_prev = df['close'].shift(1)

    tr1 = high - low
    tr2 = (high - close_prev).abs()
    tr3 = (low - close_prev).abs()

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(window=period).mean()

def calculate_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate the Average Directional Index (ADX) to measure trend strength.
    Values > 25 typically indicate a strong trend.
    """
    high = df['high']
    low = df['low']
    close = df['close']

    plus_dm = high.diff().clip(lower=0)
    minus_dm = (-low.diff()).clip(lower=0)

    # Adjust DM based on which movement is larger
    plus_dm = np.where((plus_dm > minus_dm) & (plus_dm > 0), plus_dm, 0)
    minus_dm = np.where((minus_dm > plus_dm) & (minus_dm > 0), minus_dm, 0)

    # True Range
    tr = pd.concat([
        (high - low),
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs()
    ], axis=1).max(axis=1)

    # Smoothing
    plus_di = 100 * (pd.Series(plus_dm).rolling(period).mean() / tr.rolling(period).mean())
    minus_di = 100 * (pd.Series(minus_dm).rolling(period).mean() / tr.rolling(period).mean())

    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    adx = dx.rolling(period).mean()
    return adx

def calculate_volume_ma(df: pd.DataFrame, period: int = 20) -> pd.Series:
    """Calculate the Moving Average of volume to filter out low-liquidity moves."""
    return df['volume'].rolling(window=period).mean()
