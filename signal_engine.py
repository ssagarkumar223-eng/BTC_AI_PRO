import pandas as pd
import numpy as np


def calculate_indicators(df):
    df = df.copy()

    df["EMA20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["EMA50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["EMA200"] = df["close"].ewm(span=200, adjust=False).mean()

    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["RSI"] = (100 - (100 / (1 + rs))).fillna(50)

    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()

    df["MACD"] = ema12 - ema26
    df["MACD_SIGNAL"] = df["MACD"].ewm(span=9, adjust=False).mean()

    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift()).abs()
    low_close = (df["low"] - df["close"].shift()).abs()

    tr = pd.concat(
        [high_low, high_close, low_close], axis=1
    ).max(axis=1)

    df["ATR"] = tr.ewm(span=14, adjust=False).mean()

    return df


def detect_structure(df):
    if len(df) < 30:
        return {
            "BOS": "Insufficient data",
            "CHoCH": "Insufficient data",
            "Liquidity Sweep": "Not detected",
            "FVG": "Not detected",
            "Order Block": "Not detected"
        }

    recent = df.iloc[-1]
    previous = df.iloc[-2]

    swing_high = df["high"].iloc[-21:-1].max()
    swing_low = df["low"].iloc[-21:-1].min()

    bos = "None"
    choch = "None"
    sweep = "None"
    fvg = "None"
    order_block = "None"

    if recent["close"] > swing_high:
        bos = "Bullish BOS"
    elif recent["close"] < swing_low:
        bos = "Bearish BOS"

    if previous["close"] < previous["open"] and recent["close"] > previous["high"]:
        choch = "Bullish CHoCH"

    elif previous["close"] > previous["open"] and recent["close"] < previous["low"]:
        choch = "Bearish CHoCH"

    if recent["low"] < swing_low and recent["close"] > swing_low:
        sweep = "Bullish Liquidity Sweep"

    elif recent["high"] > swing_high and recent["close"] < swing_high:
        sweep = "Bearish Liquidity Sweep"

    if recent["low"] > df["high"].iloc[-3]:
        fvg = "Bullish FVG"

    elif recent["high"] < df["low"].iloc[-3]:
        fvg = "Bearish FVG"

    if previous["close"] < previous["open"] and recent["close"] > previous["high"]:
        order_block = "Bullish Order Block"

    elif previous["close"] > previous["open"] and recent["close"] < previous["low"]:
        order_block = "Bearish Order Block"

    return {
        "BOS": bos,
        "CHoCH": choch,
        "Liquidity Sweep": sweep,
        "FVG": fvg,
        "Order Block": order_block
    }


def generate_trade_signal(df, df_15m=None):

    if len(df) < 200:
        return {
            "signal": "WAIT",
            "entry": 0,
            "sl": 0,
            "tp1": 0,
            "tp2": 0,
            "tp3": 0,
            "risk_reward": 0,
            "long_score": 0,
            "short_score": 0
        }

    df = calculate_indicators(df)

    candle = df.iloc[-2]
    previous = df.iloc[-3]

    long_score = 0
    short_score = 0

    # EMA trend
    if candle["EMA20"] > candle["EMA50"]:
        long_score += 20
    else:
        short_score += 20

    if candle["close"] > candle["EMA200"]:
        long_score += 15
    else:
        short_score += 15

    # RSI momentum
    if 50 < candle["RSI"] < 70:
        long_score += 15

    elif 30 < candle["RSI"] < 50:
        short_score += 15

    # MACD confirmation
    if candle["MACD"] > candle["MACD_SIGNAL"]:
        long_score += 15
    else:
        short_score += 15

    # Volume confirmation
    avg_volume = df["volume"].iloc[-22:-2].mean()

    if candle["volume"] > avg_volume:
        if candle["close"] > candle["open"]:
            long_score += 15
        elif candle["close"] < candle["open"]:
            short_score += 15

    # Price action
    if candle["close"] > previous["high"]:
        long_score += 20

    elif candle["close"] < previous["low"]:
        short_score += 20

    # 15m trend confirmation (optional)
    if df_15m is not None and len(df_15m) >= 200:
        higher = calculate_indicators(df_15m).iloc[-2]

        if higher["EMA20"] > higher["EMA50"]:
            long_score += 10
        else:
            short_score += 10

    entry = float(candle["close"])
    atr = float(candle["ATR"])

    signal = "WAIT"
    sl = tp1 = tp2 = tp3 = 0
    risk_reward = 0

    if long_score >= 60 and long_score > short_score:
        signal = "BUY"
        sl = entry - (atr * 1.5)
        risk = entry - sl
        tp1 = entry + risk
        tp2 = entry + (risk * 2)
        tp3 = entry + (risk * 3)
        risk_reward = 3

    elif short_score >= 60 and short_score > long_score:
        signal = "SELL"
        sl = entry + (atr * 1.5)
        risk = sl - entry
        tp1 = entry - risk
        tp2 = entry - (risk * 2)
        tp3 = entry - (risk * 3)
        risk_reward = 3

    return {
        "signal": signal,
        "entry": round(entry, 2),
        "sl": round(sl, 2),
        "tp1": round(tp1, 2),
        "tp2": round(tp2, 2),
        "tp3": round(tp3, 2),
        "risk_reward": risk_reward,
        "long_score": long_score,
        "short_score": short_score
    }