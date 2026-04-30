import streamlit as st
import pandas as pd

# -----------------------------
# SAFE IMPORT (yfinance)
# -----------------------------
try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False

st.set_page_config(page_title="Advanced DCF App", layout="wide")

st.title("📊 Advanced DCF Valuation Tool")

# -----------------------------
# STOCK INPUT
# -----------------------------
st.sidebar.header("📌 Company Selection")

ticker = st.sidebar.text_input("Enter Stock Ticker", value="AAPL").upper()

# Defaults (fallback if data fails)
revenue = 1000
shares = 100
ebit_margin = 0.20

# -----------------------------
# FETCH DATA (ANY STOCK)
# -----------------------------
if YFINANCE_AVAILABLE:
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        financials = stock.financials

        # Revenue
        if financials is not None and not financials.empty:
            if "Total Revenue" in financials.index:
                revenue = financials.loc["Total Revenue"].iloc[0] / 1e6

        # EBIT margin (approx from historical data)
        try:
            if "Operating Income" in financials.index and "Total Revenue" in financials.index:
                op_inc = financials.loc["Operating Income"].iloc[0]
                rev = financials.loc["Total Revenue"].iloc[0]
                ebit_margin = op_inc / rev
        except:
            pass

        # Shares outstanding (IMPORTANT)
        shares = info.get("sharesOutstanding", 100_000_000) / 1e6

        st.success(f"Live data loaded for {ticker}")

    except:
        st.warning("Could not fully load data — using default assumptions.")
else:
    st.warning("yfinance not installed — using default assumptions.")

# -----------------------------
# DISPLAY COMPANY DATA (NEW SECTION)
# -----------------------------
st.subheader("📊 Company Data Used in Model")

st.write(f"""
- Revenue: **{revenue:,.2f} ($M)**
- EBIT Margin: **{ebit_margin:.1%}**
- Shares Outstanding: **{shares:,.2f} million shares**
""")

st.info("""
📌 Shares Outstanding is the total number of shares issued by the company.

It is used to convert total equity value into a per-share value:
**Value per Share = Equity Value ÷ Shares Outstanding**
""")

# -----------------------------
# ASSUMPTIONS
# -----------------------------
st.sidebar.header("📈 Growth Assumptions")
growth_rate = st.sidebar.number_input("Revenue Growth Rate (%)", value=5.0) / 100

st.sidebar.header("📉 Discounting Assumptions")
discount_rate = st.sidebar.number_input("WACC (%)", value=10.0) / 100
terminal_growth = st.sidebar.number_input("Terminal Growth (%)", value=2.5) / 100

st.sidebar.header("⚙️ Other Assumptions")
tax_rate = st.sidebar.number_input("Tax Rate (%)", value=21.0) / 100
capex_pct = st.sidebar.number_input("CapEx (% Revenue)", value=5.0) / 100
wc_pct = st.sidebar.number_input("Working Capital (% Revenue)", value=2.0) / 100
years = st.sidebar.slider("Projection Years", 3, 10, 5)
net_debt = st.sidebar.number_input("Net Debt ($M)", value=500.0)

# EBIT margin override (still editable)
ebit_margin = st.sidebar.number_input(
    "EBIT Margin (%)",
    value=float(ebit_margin * 100)
) / 100

# -----------------------------
# DCF MODEL
# -----------------------------
revenues = []
fcfs = []

rev = revenue

for i in range(years):
    rev *= (1 + growth_rate)
    ebit = rev * ebit_margin
    nopat = ebit * (1 - tax_rate)
    capex = rev * capex_pct
    wc = rev * wc_pct

    fcf = nopat - capex - wc

    revenues.append(rev)
    fcfs.append(fcf)

# Terminal value
terminal_value = fcfs[-1] * (1 + terminal_growth) / (discount_rate - terminal_growth)

discounted_fcfs = [
    fcf / ((1 + discount_rate) ** (i + 1))
    for i, fcf in enumerate(fcfs)
]

discounted_terminal = terminal_value / ((1 + discount_rate) ** years)

enterprise_value = sum(discounted_fcfs) + discounted_terminal
equity_value = enterprise_value - net_debt
value_per_share = equity_value / shares

# -----------------------------
# RESULTS
# -----------------------------
st.header("📈 Valuation Results")

col1, col2, col3 = st.columns(3)

col1.metric("Enterprise Value ($M)", f"{enterprise_value:,.2f}")
col2.metric("Equity Value ($M)", f"{equity_value:,.2f}")
col3.metric("Value per Share ($)", f"{value_per_share:,.2f}")

# -----------------------------
# INVESTMENT INSIGHT
# -----------------------------
st.header("📊 Investment Insight")

market_price = st.number_input("Current Market Price ($)", value=50.0)

if value_per_share > market_price:
    st.success("✅ UNDERVALUED")
elif value_per_share < market_price:
    st.error("⚠️ OVERVALUED")
else:
    st.info("Fairly valued")

# -----------------------------
# RISK INTERPRETATION
# -----------------------------
st.header("🧠 Risk Interpretation")

if discount_rate < 0.07:
    st.success("🟢 Low risk")
elif discount_rate < 0.10:
    st.info("🟡 Moderate risk")
elif discount_rate < 0.13:
    st.warning("🟠 Elevated risk")
else:
    st.error("🔴 High risk")

# -----------------------------
# TERMINAL VALUE INSIGHT
# -----------------------------
tv_pct = discounted_terminal / enterprise_value

st.header("📉 Terminal Value Impact")

st.write(f"Terminal Value = **{tv_pct:.1%}** of total value")

if tv_pct > 0.75:
    st.warning("⚠️ High reliance on terminal assumptions")
else:
    st.success("More grounded in near-term cash flows")

# -----------------------------
# TABLE
# -----------------------------
df = pd.DataFrame({
    "Year": range(1, years + 1),
    "Revenue": revenues,
    "FCF": fcfs
})

st.header("📊 Projection Table")
st.dataframe(df)

st.header("📈 Growth Chart")
st.line_chart(df.set_index("Year"))