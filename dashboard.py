import streamlit as st
import ccxt
import pandas as pd
import plotly.graph_objects as go
st.title("BTC AI PRO TEST")
st.success("streamlit is working!")

from signal_engine import detect_structure, generate_trade_signal


# PAGE CONFIG
st.set_page_config(
    page_title="BTC AI PRO",
    page_icon="₿",
    layout="wide"
)


# DARK THEME
st.markdown("""
<style>
.stApp {
    background-color: #080d18;
    color: white;
}
[data-testid="stMetric"] {
    background-color: #141c2b;
    padding: 15px;
    border-radius: 10px;
}
h1, h2, h3 {
    color: #00d4ff;
}
</style>
""", unsafe_allow_html=True)


# BINANCE USDT-M FUTURES
exchange = ccxt.binanceusdm({
    "enableRateLimit": True
})

SYMBOL = "BTC/USDT:USDT"


# HEADER
st.title("₿ BTC AI PRO")
st.caption("AI-ASSISTED BTC FUTURES SCALPING SYSTEM")

timeframe = st.selectbox(
    "SCALPING TIMEFRAME",
    ["5m", "15m"],
    index=0
)


def fetch_dataframe(tf):

    candles = exchange.fetch_ohlcv(
        SYMBOL,
        timeframe=tf,
        limit=200
    )

    df = pd.DataFrame(
        candles,
        columns=[
            "time",
            "open",
            "high",
            "low",
            "close",
            "volume"
        ]
    )

    df["time"] = pd.to_datetime(
        df["time"],
        unit="ms"
    )

    return df


def add_indicators(df):

    df = df.copy()

    df["EMA20"] = df["close"].ewm(
        span=20,
        adjust=False
    ).mean()

    df["EMA50"] = df["close"].ewm(
        span=50,
        adjust=False
    ).mean()

    df["EMA200"] = df["close"].ewm(
        span=200,
        adjust=False
    ).mean()

    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14,
        adjust=False
    ).mean()

    rs = avg_gain / avg_loss.replace(0, float("nan"))

    df["RSI"] = (
        100 - (100 / (1 + rs))
    ).fillna(50)

    ema12 = df["close"].ewm(
        span=12,
        adjust=False
    ).mean()

    ema26 = df["close"].ewm(
        span=26,
        adjust=False
    ).mean()

    df["MACD"] = ema12 - ema26

    df["MACD_SIGNAL"] = df["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    high_low = df["high"] - df["low"]

    high_close = (
        df["high"] - df["close"].shift()
    ).abs()

    low_close = (
        df["low"] - df["close"].shift()
    ).abs()

    tr = pd.concat(
        [high_low, high_close, low_close],
        axis=1
    ).max(axis=1)

    df["ATR"] = tr.ewm(
        span=14,
        adjust=False
    ).mean()

    return df


@st.fragment(run_every="10s")
def dashboard():

    try:

        # LIVE PRICE
        ticker = exchange.fetch_ticker(SYMBOL)
        price = ticker["last"]

        # MAIN TIMEFRAME
        df = fetch_dataframe(timeframe)
        df = add_indicators(df)

        # 15M CONFIRMATION
        df_15m = fetch_dataframe("15m")

        # SUPPORT AND RESISTANCE
        support = df["low"].iloc[-22:-2].min()
        resistance = df["high"].iloc[-22:-2].max()

        last = df.iloc[-2]

        # TRADE SIGNAL
        trade = generate_trade_signal(
            df,
            df_15m
        )

        signal = trade.get("signal", "WAIT")

        # TOP METRICS
        st.divider()

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "BTC FUTURES PRICE",
            f"${price:,.2f}"
        )

        c2.metric(
            "RSI",
            f"{last['RSI']:.2f}"
        )

        c3.metric(
            "TIMEFRAME",
            timeframe
        )

        c4.metric(
            "ATR",
            f"{last['ATR']:.2f}"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "SUPPORT",
            f"${support:,.2f}"
        )

        c2.metric(
            "RESISTANCE",
            f"${resistance:,.2f}"
        )

        # SIGNAL PANEL
        st.divider()
        st.subheader("⚡ LIVE SCALPING SIGNAL")

        if signal == "BUY":

            st.success("🟢 LONG / BUY SIGNAL")

        elif signal == "SELL":

            st.error("🔴 SHORT / SELL SIGNAL")

        else:

            st.warning("🟡 WAIT - NO CONFIRMED SETUP")

        # SCORES
        c1, c2 = st.columns(2)

        c1.metric(
            "LONG SCORE",
            f"{trade['long_score']} / 100"
        )

        c2.metric(
            "SHORT SCORE",
            f"{trade['short_score']} / 100"
        )

        # ENTRY AND TARGETS
        if signal in ["BUY", "SELL"]:

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "ENTRY",
                f"${trade['entry']:,.2f}"
            )

            c2.metric(
                "STOP LOSS",
                f"${trade['sl']:,.2f}"
            )

            c3.metric(
                "RISK REWARD",
                f"1:{trade['risk_reward']}"
            )

            c1, c2, c3 = st.columns(3)
            c1.metric(
                "TARGET 1",
                f"${trade['tp1']:,.2f}"
            )

            c2.metric(
                "TARGET 2",
                f"${trade['tp2']:,.2f}"
            )

            c3.metric(
                "TARGET 3",
                f"${trade['tp3']:,.2f}"
            )

        # CANDLESTICK CHART
        st.divider()
        st.subheader("📊 PROFESSIONAL BTC CHART")

        fig = go.Figure()

        fig.add_trace(go.Candlestick(
            x=df["time"],
            open=df["open"],
            high=df["high"],
            low=df["low"],
            close=df["close"],
            name="BTC"
        ))

        for ema, name in [
            ("EMA20", "EMA 20"),
            ("EMA50", "EMA 50"),
            ("EMA200", "EMA 200")
        ]:

            fig.add_trace(go.Scatter(
                x=df["time"],
                y=df[ema],
                name=name
            ))

        fig.add_hline(
            y=support,
            line_dash="dash",
            annotation_text="SUPPORT"
        )

        fig.add_hline(
            y=resistance,
            line_dash="dash",
            annotation_text="RESISTANCE"
        )

        if signal in ["BUY", "SELL"]:

            levels = [
                ("ENTRY", trade["entry"]),
                ("STOP LOSS", trade["sl"]),
                ("TP1", trade["tp1"]),
                ("TP2", trade["tp2"]),
                ("TP3", trade["tp3"])
            ]

            for name, value in levels:

                fig.add_hline(
                    y=value,
                    line_dash="dot",
                    annotation_text=name
                )

        fig.update_layout(
            template="plotly_dark",
            height=600,
            xaxis_rangeslider_visible=False
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # VOLUME
        st.subheader("VOLUME ANALYSIS")

        volume_fig = go.Figure()

        volume_fig.add_trace(go.Bar(
            x=df["time"],
            y=df["volume"],
            name="Volume"
        ))

        volume_fig.update_layout(
            template="plotly_dark",
            height=250
        )

        st.plotly_chart(
            volume_fig,
            use_container_width=True
        )

        # MACD
        st.subheader("MACD ANALYSIS")

        macd_fig = go.Figure()

        macd_fig.add_trace(go.Scatter(
            x=df["time"],
            y=df["MACD"],
            name="MACD"
        ))

        macd_fig.add_trace(go.Scatter(
            x=df["time"],
            y=df["MACD_SIGNAL"],
            name="SIGNAL"
        ))

        macd_fig.update_layout(
            template="plotly_dark",
            height=250
        )

        st.plotly_chart(
            macd_fig,
            use_container_width=True
        )

        # SMART MONEY CONCEPTS
        st.divider()
        st.subheader("🧠 SMART MONEY CONCEPTS")

        smc = detect_structure(df)

        c1, c2, c3 = st.columns(3)

        c1.metric("BOS", smc["BOS"])
        c2.metric("CHoCH", smc["CHoCH"])

        c3.metric(
            "LIQUIDITY SWEEP",
            smc["Liquidity Sweep"]
        )

        c1, c2 = st.columns(2)

        c1.metric("FVG", smc["FVG"])

        c2.metric(
            "ORDER BLOCK",
            smc["Order Block"]
        )

        # MARKET INFORMATION
        st.divider()

        st.caption(
            "Exchange: Binance USDT-M Futures | "
            "Data Refresh: 10 Seconds | "
            "Strategy: 5m + 15m Scalping"
        )

    except Exception as e:

        st.error(f"Dashboard Error: {e}")

st.write("BTC AI PRO DASHBOARD STARTED")
dashboard()
