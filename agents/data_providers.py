import asyncio
import json
import random
import math
from spade.agent import Agent
from spade.message import Message
from spade.behaviour import PeriodicBehaviour
from config import SIMULATION_TICK_RATE, RISK_FREE_RATE, AGENT_JIDS
from utils.math_eng import calculate_black_scholes

class TickerAgent(Agent):
    class GeometricBrownianMotionEngine(PeriodicBehaviour):
        def __init__(self, period):
            super().__init__(period=period)
            self.spot = 150.0
            self.drift = 0.06
            self.base_vol = 0.25
            self.dt = 1.0 / 252.0
            
        async def run(self):
            random_shock = random.gauss(0.0, 1.0)
            growth = (self.drift - 0.5 * self.base_vol**2) * self.dt
            diffusion = self.base_vol * math.sqrt(self.dt) * random_shock
            self.spot *= math.exp(growth + diffusion)
            self.base_vol = max(0.10, min(0.75, self.base_vol + random.gauss(0, 0.015)))

            strikes = [round(self.spot * multiplier, 0) for multiplier in [0.90, 0.95, 1.00, 1.05, 1.10]]
            expiry = 45.0 / 365.0 
            
            option_chain = []
            for k in strikes:
                c_p, c_d, c_v = calculate_black_scholes(self.spot, k, expiry, RISK_FREE_RATE, self.base_vol, "CALL")
                p_p, p_d, p_v = calculate_black_scholes(self.spot, k, expiry, RISK_FREE_RATE, self.base_vol, "PUT")
                
                option_chain.append({
                    "strike": k, "expiry": expiry,
                    "call": {"premium": c_p, "delta": c_d, "vega": c_v},
                    "put": {"premium": p_p, "delta": p_d, "vega": p_v}
                })

            broadcast_packet = {
                "type": "TICKER_CHAIN",
                "spot": round(self.spot, 2),
                "chain_iv": round(self.base_vol, 4),
                "chain": option_chain
            }

            for target_key in ["VOL_ARB", "GAMMA_SCALPER", "STAT_ARB", "TREND_FOLLOWER", "MEAN_REVERSION"]:
                msg = Message(to=AGENT_JIDS[target_key], body=json.dumps(broadcast_packet))
                msg.set_metadata("performative", "inform")
                await self.send(msg)

    async def setup(self):
        print("[DATA] Ticker Agent initialising GBM Quantitative Options Engine...")
        self.add_behaviour(self.GeometricBrownianMotionEngine(period=SIMULATION_TICK_RATE))


class RoundupAgent(Agent):
    class HiddenMarkovRegimeEngine(PeriodicBehaviour):
        def __init__(self, period):
            super().__init__(period=period)
            self.regimes = ["EXPANSION", "PANIC_VOL", "COMPRESSION"]
            self.current_regime = "COMPRESSION"

        async def run(self):
            roll = random.random()
            if roll > 0.85:
                self.current_regime = random.choice(self.regimes)
                print(f"\n[MACRO REGIME CHANGE] -> System shifting to regime matrix: {self.current_regime}\n")
            
            broadcast_packet = {
                "type": "REGIME_ROUNDUP",
                "regime": self.current_regime,
                "macro_correlation": round(random.uniform(0.4, 0.85), 2)
            }

            for target_key in ["VOL_ARB", "GAMMA_SCALPER", "STAT_ARB", "TREND_FOLLOWER", "MEAN_REVERSION"]:
                msg = Message(to=AGENT_JIDS[target_key], body=json.dumps(broadcast_packet))
                msg.set_metadata("performative", "inform")
                await self.send(msg)

    async def setup(self):
        print("[DATA] Roundup Agent structuring Macro Regime Overlays...")
        self.add_behaviour(self.HiddenMarkovRegimeEngine(period=SIMULATION_TICK_RATE * 6))