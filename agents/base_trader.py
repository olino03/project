import os
import csv
import json

from collections import deque
from datetime import datetime
from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message
from config import INITIAL_BOOK_CASH

class BaseTraderAgent(Agent):
    def __init__(self, jid, password, initial_cash=INITIAL_BOOK_CASH):
        super().__init__(jid, password, verify_security=False)
        self.cash = initial_cash
        self.portfolio_positions = [] 
        self.underlying_shares = 0.0
        self.spot_history = deque(maxlen=100)
        self.iv_history = deque(maxlen=100)
        self.current_spot = 0.0
        self.current_market_regime = "COMPRESSION"
        self.total_delta_exposure = 0.0
        self.total_vega_exposure = 0.0

    class MarketIngestionEngine(CyclicBehaviour):
        async def run(self):
            msg = await self.receive(timeout=2)
            if msg:
                payload = json.loads(msg.body)
                msg_type = payload.get("type")

                if msg_type == "TICKER_CHAIN":
                    self.agent.current_spot = payload["spot"]
                    self.agent.spot_history.append(payload["spot"])
                    self.agent.iv_history.append(payload["chain_iv"])
                    await self.agent.process_market_tick(payload["chain"])
                    
                    try:
                        os.makedirs("states", exist_ok=True)
                        
                        with open("states/trading_log.csv", mode="a", newline="") as file:
                            writer = csv.writer(file)
                            writer.writerow([
                                datetime.now().isoformat(), 
                                self.agent.name, 
                                "HEARTBEAT", 
                                0, 0, 
                                self.agent.current_spot, 
                                self.agent.calculate_portfolio_value()
                            ])
                        
                        state = {
                            "cash": round(self.agent.cash, 2),
                            "equity": round(self.agent.calculate_portfolio_value(), 2),
                            "shares_held": round(self.agent.underlying_shares, 2),
                            "positions": self.agent.portfolio_positions
                        }
                        
                        with open(f"states/{self.agent.name}_state.json", "w") as f:
                            json.dump(state, f)
                            
                    except Exception:
                        pass

                elif msg_type == "REGIME_ROUNDUP":
                    self.agent.current_market_regime = payload["regime"]
                    self.agent.handle_macro_update(payload)

    def execute_option_order(self, option_type: str, side: str, strike: float, expiry: float, qty: int, premium: float, delta: float, vega: float):
        """Validates margins and adds structural options contracts to portfolio."""
        contract_multiplier = 100
        notional_cost = premium * qty * contract_multiplier

        if side.upper() == "LONG":
            if self.cash < notional_cost:
                print(f"[{self.name.upper()}] ORDER REJECTED: Insufficient Margin for Long Position.")
                return False
            self.cash -= notional_cost
        else:
            self.cash += notional_cost

        self.portfolio_positions.append({
            "type": option_type.upper(),
            "side": side.upper(),
            "strike": strike,
            "expiry": expiry,
            "qty": qty,
            "entry_premium": premium,
            "delta": delta,
            "vega": vega
        })
        print(f"[{self.name.upper()}] ORDER EXECUTED -> {side.upper()} {qty}x Strike {strike} {option_type} @ ${premium:.2f}")
        
        os.makedirs("states", exist_ok=True)
        with open("states/trading_log.csv", mode="a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([datetime.now().isoformat(), self.name, f"{side.upper()} {option_type}", strike, premium, self.current_spot, self.calculate_portfolio_value()])
        return True

    def execute_underlying_hedge(self, targeted_shares: float):
        share_difference = targeted_shares - self.underlying_shares
        transaction_cost = share_difference * self.current_spot
        
        if self.cash < transaction_cost:
            print(f"[{self.name.upper()}] HEDGE FAILURE: Capital ceiling hit.")
            return

        self.cash -= transaction_cost
        self.underlying_shares = targeted_shares
        if abs(share_difference) > 0.01:
            print(f"[{self.name.upper()}] DELTA REBALANCED: Re-hedged {share_difference:+.2f} shares. Position now: {self.underlying_shares:.2f} shares.")

    def calculate_portfolio_value(self) -> float:
        portfolio_options_value = 0.0
        for pos in self.portfolio_positions:
            intrinsic = max(0.0, self.current_spot - pos["strike"]) if pos["type"] == "CALL" else max(0.0, pos["strike"] - self.current_spot)
            multiplier = 1.0 if pos["side"] == "LONG" else -1.0
            portfolio_options_value += (intrinsic * pos["qty"] * 100) * multiplier

        underlying_value = self.underlying_shares * self.current_spot
        return self.cash + portfolio_options_value + underlying_value

    async def process_market_tick(self, option_chain):
        pass

    def handle_macro_update(self, macro_payload):
        pass

    async def setup(self):
        self.add_behaviour(self.MarketIngestionEngine())