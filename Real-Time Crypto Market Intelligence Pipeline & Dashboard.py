import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime

# 1. Page Configuration
st.set_page_config(
    page_title="Global Crypto Market Intelligence",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Global Market Intelligence Pipeline")
st.markdown(
    "This dashboard fetches real-time data from the CoinGecko API, processes it via Pandas, and visualizes market trends.")


# 2. Data Ingestion & ETL Pipeline Function
@st.cache_data(ttl=60)  # Caches data for 60 seconds to avoid hitting API rate limits
def fetch_and_process_data():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 100,
        "page": 1,
        "sparkline": "false",
        "price_change_percentage": "24h,7d"
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        raw_data = response.json()

        # Convert to Pandas DataFrame
        df = pd.DataFrame(raw_data)

        # DATA CLEANING & TRANSFORMATION Pipeline
        columns_to_keep = [
            'id', 'name', 'symbol', 'current_price', 'market_cap',
            'market_cap_rank', 'total_volume', 'high_24h', 'low_24h',
            'price_change_percentage_24h_in_currency', 'price_change_percentage_7d_in_currency'
        ]
        df = df[columns_to_keep]

        # Rename columns for presentation clarity
        df.rename(columns={
            'price_change_percentage_24h_in_currency': '24h_Change_%',
            'price_change_percentage_7d_in_currency': '7d_Change_%'
        }, inplace=True)

        # Handle Null Values
        df.fillna(0, inplace=True)

        return df, "Success"
    except Exception as e:
        return pd.DataFrame(), f"API Error: {str(e)}"


# 3. Execute Pipeline
df, status = fetch_and_process_data()

if status != "Success":
    st.error(f"Failed to fetch data: {status}")
else:
    # 4. Top KPI Metrics Cards
    st.subheader("📌 Market Highlights (Top 100 Assets)")

    total_market_cap = df['market_cap'].sum()
    total_volume = df['total_volume'].sum()
    avg_24h_change = df['24h_Change_%'].mean()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Market Cap (Top 100)", f"${total_market_cap:,.0f}")
    col2.metric("Total 24h Volume", f"${total_volume:,.0f}")
    col3.metric("Average 24h Price Change", f"{avg_24h_change:.2f}%")

    st.markdown("---")

    # 5. Sidebar Filters
    st.sidebar.header("🔍 Filter Analytics")
    search_query = st.sidebar.text_input("Search Asset by Name", "")
    min_market_cap = st.sidebar.slider("Minimum Market Cap ($ Millions)", 0, 100000, 0) * 1_000_000

    # Apply filters to dataframe
    filtered_df = df[df['name'].str.contains(search_query, case=False)]
    filtered_df = filtered_df[filtered_df['market_cap'] >= min_market_cap]

    # 6. Interactive Data Visualizations
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📈 Top 10 Assets by Market Cap")
        top_10 = filtered_df.head(10)
        fig_bar = px.bar(
            top_10,
            x='name',
            y='market_cap',
            text_auto='.2s',
            labels={'market_cap': 'Market Cap (USD)', 'name': 'Asset'},
            color='market_cap',
            color_continuous_scale='Blues'
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_right:
        st.subheader("🔄 Price Change Distribution (24h)")
        fig_scatter = px.scatter(
            filtered_df,
            x='current_price',
            y='24h_Change_%',
            size='market_cap',
            hover_name='name',
            log_x=True,
            labels={'current_price': 'Current Price (Log Scale)', '24h_Change_%': '24h Change (%)'},
            color='24h_Change_%',
            color_continuous_scale='RdYlGn'
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    # 7. Cleaned Data Table Display
    st.subheader("📋 Cleaned Dataset Dashboard View")
    st.dataframe(
        filtered_df[
            ['market_cap_rank', 'name', 'symbol', 'current_price', 'market_cap', '24h_Change_%', '7d_Change_%']],
        use_container_width=True,
        hide_index=True
    )

    st.caption(f"Data last fetched at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (Cached for 1 minute)")