import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import json
import os
import time

st.set_page_config(page_title="MAS Trading Terminal", layout="wide", initial_sidebar_state="collapsed")

col_title, col_toggle = st.columns([4, 1])
with col_title:
    st.title("Multi-Agent Options Desk")
with col_toggle:
    st.write("")
    st.write("")
    auto_refresh = st.toggle("Live Auto-Refresh", value=True)

try:
    log_path = os.path.join('states', 'trading_log.csv')
    df = pd.read_csv(log_path, names=['Time', 'Agent', 'Action', 'Strike', 'Premium', 'Spot', 'Equity'])
    df['Time'] = pd.to_datetime(df['Time'])
    
    current_spot = df['Spot'].iloc[-1]
    latest_equity = df.groupby('Agent').last()['Equity'].sum()

    if 'history_df' not in st.session_state:
        st.session_state.history_df = df.copy()

    col1, col2, col3 = st.columns(3)
    col1.metric("Live Spot Price", f"${current_spot:.2f}")
    col2.metric("System Net Liquidation", f"${latest_equity:,.2f}")
    col3.metric("Active Agents", len(df['Agent'].unique()) - 1)

    tab1, tab2 = st.tabs(["Live Monitor", "Deep Analysis"])

    agent_colors = px.colors.qualitative.Set1
    symbols = ['triangle-up', 'triangle-down', 'circle', 'square', 'diamond', 'cross']

    def generate_chart(data, title):
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=data['Time'], y=data['Spot'], mode='lines', name='Asset (GBM)', line=dict(color='#00ff9d', width=2)))
        
        trades = data[data['Action'] != 'HEARTBEAT']
        unique_agents = trades['Agent'].unique()
        
        for i, agent in enumerate(unique_agents):
            agent_trades = trades[trades['Agent'] == agent]
            color = agent_colors[i % len(agent_colors)]
            symbol = symbols[i % len(symbols)]
            
            fig.add_trace(go.Scatter(
                x=agent_trades['Time'], y=agent_trades['Spot'], 
                mode='markers', name=f"{agent.split('@')[0].upper()}",
                marker=dict(color=color, size=14, symbol=symbol, line=dict(width=1, color='white')),
                text=agent_trades['Agent'] + ": " + agent_trades['Action'],
                hoverinfo='text'
            ))

        fig.update_layout(
            height=500, template='plotly_dark', margin=dict(l=0, r=0, t=40, b=0),
            title=title, xaxis_title="Time", yaxis_title="Price ($)",
            uirevision='constant'
        )
        return fig

    with tab1:
        last_time = df['Time'].iloc[-1]
        rolling_df = df[df['Time'] >= last_time - pd.Timedelta(seconds=60)]
        st.plotly_chart(generate_chart(rolling_df, "Live Geometric Brownian Motion (Last 60 Seconds)"), use_container_width=True)

    with tab2:
        colA, colB = st.columns([3, 1])
        with colA:
            st.markdown("*(This chart is disconnected from the live feed so you can zoom/pan smoothly. Click the button to sync the latest data.)*")
        with colB:
            if st.button("Sync Latest Data", use_container_width=True):
                st.session_state.history_df = df.copy()
                
        st.plotly_chart(generate_chart(st.session_state.history_df, "Frozen Simulation Trajectory"), use_container_width=True)

    st.subheader("Live Agent Portfolios & Positions")
    
    state_dir = 'states'
    if os.path.exists(state_dir):
        agent_files = [f for f in os.listdir(state_dir) if f.endswith('_state.json')]
        
        if agent_files:
            cols = st.columns(len(agent_files))
            for idx, file in enumerate(agent_files):
                agent_name = file.replace("_state.json", "")
                
                with open(os.path.join(state_dir, file), 'r') as f:
                    state = json.load(f)
                
                with cols[idx]:
                    st.markdown(f"### {agent_name.replace('ticker@localhost', '').upper()}")
                    st.markdown(f":green[Net Liq: \${state['equity']:,.2f}  Cash: ${state['cash']:,.2f}]")
                    st.write(f"Delta Hedge (Shares): {state['shares_held']}")
                    
                    if state['positions']:
                        pos_df = pd.DataFrame(state['positions'])
                        pos_df = pos_df[['type', 'side', 'qty', 'strike', 'entry_premium', 'delta']]
                        st.dataframe(pos_df, hide_index=True, use_container_width=True)
                    else:
                        st.info("No active options positions.")
        else:
            st.warning("Waiting for agents to broadcast state...")

except Exception as e:
    st.warning("Awaiting market data pipeline...")

if auto_refresh:
    time.sleep(1)
    st.rerun()