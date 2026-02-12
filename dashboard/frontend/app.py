import streamlit as st
import pandas as pd
import requests
import time
import plotly.express as px
import os

st.set_page_config(
    page_title="Crypto Bot Dashboard",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 Crypto Bot Dashboard")

# Backend URL (Assuming running on same machine)
API_URL = "http://localhost:8000"

# Fallback for when backend is not running yet
if "stats" not in st.session_state:
    st.session_state.stats = {}

def fetch_data(endpoint):
    try:
        response = requests.get(f"{API_URL}/{endpoint}", timeout=5)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        # Don't show error continuously, just log/ignore
        pass
    return None

# Sidebar
st.sidebar.header("Controls")
if st.sidebar.button("Refresh Data"):
    st.rerun()

# Auto Refresh logic? Streamlit doesn't support built-in auto refresh cleanly without external component
# But we can assume user refreshes manually or we use st.empty loops (which blocks UI).
# For now, stick to manual refresh or simple rerun.

# 1. Stats Row
stats_data = fetch_data("stats")
if stats_data:
    st.session_state.stats = stats_data

stats = st.session_state.stats

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Trades", stats.get('total_trades', 0))
col2.metric("Wins", stats.get('wins', 0))
col3.metric("Win Rate", f"{stats.get('win_rate', 0)}%")
col4.metric("Total Profit", f"${stats.get('total_profit', 0)}")

if not stats_data:
    st.warning("Backend API not reachable. Displaying cached data if available.")

# 2. RL Status
rl_status = fetch_data("rl_status")
if rl_status:
    st.info(f"🧠 RL Model: {'✅ Loaded' if rl_status['model_exists'] else '❌ Not Found (Need Training)'}")

# 3. Charts & Tables
col_main, col_logs = st.columns([2, 1])

with col_main:
    st.subheader("Recent Trades")
    trades_data = fetch_data("trades?limit=20")
    if trades_data:
        df = pd.DataFrame(trades_data)
        if not df.empty:
            # Reorder columns
            cols = ['id', 'symbol', 'side', 'entry_price', 'exit_price', 'profit', 'entry_time', 'reasoning']
            available_cols = [c for c in cols if c in df.columns]

            st.dataframe(df[available_cols], use_container_width=True)

            # Simple Profit Chart
            if 'entry_time' in df.columns and 'profit' in df.columns:
                df['entry_time'] = pd.to_datetime(df['entry_time'])
                fig = px.bar(df, x='entry_time', y='profit', color='symbol', title="Profit per Trade")
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No trades recorded yet.")

with col_logs:
    st.subheader("Live Logs")
    # Read log file directly if possible (since we are on same machine usually)
    # Or fetch from API
    log_data = fetch_data("logs?lines=30")
    if log_data and 'logs' in log_data:
        logs = log_data['logs']
        # Reverse to show newest first?
        # logs.reverse()
        log_text = "".join(logs)
        st.text_area("Bot Logs", log_text, height=600)

st.markdown("---")
st.caption("Crypto Bot Admin Dashboard • 2024")
