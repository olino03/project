# Multi-Agent Options Trading Simulation

## Project Overview
This project is a decentralized, stochastic multi-agent trading firm built using **SPADE**. It simulates a high-frequency, institutional quantitative options trading desk. 

Instead of basic rule-based logic, this platform implements mathematical asset pricing models, a native Black-Scholes options pricing engine, and cross-agent XMPP communication protocols to handle delta risk mitigation, volatility risk premiums, and regime-dependent portfolio deployment.

---

## Agent System Architecture
The platform is broken down into **7 highly decoupled intelligent agents** communicating asynchronously:

### Data Providers
1. **Ticker Agent:** Simulates the underlying asset's continuous spot price using Geometric Brownian Motion (GBM). It calculates an entire ATM/OTM options chain (Calls and Puts) with corresponding Greeks (Delta, Vega) and broadcasts it to the network every second.
2. **Roundup Agent:** Acts as the macroeconomic overlay. It calculates rolling historical metrics and processes a Hidden Markov-like market regime switch (e.g., EXPANSION, PANIC_VOL, COMPRESSION).

### Trading Desks
3. **Delta-Neutral Volatility Arbitrage Agent:** Monitors the spread between Implied Volatility (IV) and Historical Volatility (HV). Executes Long Straddles when options are cheap and dynamically shorts the underlying asset to maintain a net-zero portfolio Delta.
4. **Gamma Scalper Agent:** Targets periods of high directional momentum (PANIC_VOL). Buys short-dated options to accumulate positive Gamma, then systematically scalps the underlying asset as the spot price moves.
5. **Statistical Arbitrage Agent:** Monitors structural breakdowns between macro regimes and asset velocity. Deploys risk-defined Vertical Bull/Bear credit spreads.
6. **Trend Follower Agent:** Uses an aggressive Exponential Moving Average (EMA) crossover to actively buy Calls on breakouts and Puts on breakdowns.
7. **Mean Reversion Agent:** Calculates rolling 2-Standard Deviation Bollinger Bands. Fades violent market moves by buying the opposite direction when the spot price pierces the outer bands.

---

## Installation & Setup Instructions

### 1. Prerequisites & XMPP Server Setup
Because SPADE agents communicate via the XMPP protocol, you must have a local XMPP server (**Prosody**) running.

**Install Prosody (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install prosody
```

**Configure Prosody Security & TLS:**
1. Open the configuration file: `sudo nano /etc/prosody/prosody.cfg.lua`
2. Ensure the following settings are active (uncommented):
```lua
allow_unencrypted_plain_auth = true
c2s_require_encryption = false
"tls"; -- Add support for secure TLS on c2s/s2s connections
```
3. Generate dummy TLS certificates for localhost:
```bash
sudo prosodyctl cert generate localhost
sudo cp /var/lib/prosody/localhost.key /etc/prosody/certs/
sudo cp /var/lib/prosody/localhost.crt /etc/prosody/certs/
sudo chown prosody:prosody /etc/prosody/certs/localhost.key
sudo chown prosody:prosody /etc/prosody/certs/localhost.crt
```
4. Restart the server: `sudo systemctl restart prosody`

### 2. Register Agent Accounts
You must register the 7 agents on your local XMPP server before starting the Python script. Run the following commands (using the password "1234" as defined in config.py):
```bash
sudo prosodyctl register ticker localhost 1234
sudo prosodyctl register roundup localhost 1234
sudo prosodyctl register vol_arb localhost 1234
sudo prosodyctl register gamma_scalper localhost 1234
sudo prosodyctl register stat_arb localhost 1234
sudo prosodyctl register trend_follower localhost 1234
sudo prosodyctl register mean_reversion localhost 1234
```

### 3. Python Environment
Create an isolated virtual environment and install the required packages:
```bash
python3 -m venv venv
source venv/bin/activate
pip install spade pika aiohttp streamlit pandas plotly
```

---

## Running the Project

The system operates across two separate processes: the backend MAS simulation and the frontend Streamlit dashboard. 

**Terminal 1: Start the Multi-Agent System**
Activate your virtual environment and run the orchestrator. The agents will authenticate, begin simulating the market, and write their telemetry to the states/ directory.
```bash
source venv/bin/activate
python3 main.py
```

**Terminal 2: Start the Live Dashboard**
In a new terminal window, activate the environment and launch the Streamlit frontend to visualize the live trades and portfolio holdings.
```bash
source venv/bin/activate
streamlit run app.py
```

The dashboard will automatically open in your default web browser at http://localhost:8501. You can toggle between the "Rolling 60s" live feed and the "Deep Analysis" frozen historical chart.