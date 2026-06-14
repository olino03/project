import statistics
from agents.base_trader import BaseTraderAgent

class DeltaNeutralVolArbAgent(BaseTraderAgent):
    async def process_market_tick(self, option_chain):
        if len(self.spot_history) < 15:
            return

        log_returns = []
        spot_list = list(self.spot_history)
        for i in range(1, len(spot_list)):
            log_returns.append(abs(spot_list[i] / spot_list[i-1]))
        
        realized_vol = statistics.stdev(log_returns) * (252 ** 0.5) if len(log_returns) > 1 else 0.2
        implied_vol = self.iv_history[-1]

        if implied_vol < (realized_vol - 0.04) and len(self.portfolio_positions) == 0:
            atm_node = min(option_chain, key=lambda x: abs(x["strike"] - self.current_spot))
            
            print(f"[VOL ARB] Edge Found! IV ({implied_vol:.2%}) < RV ({realized_vol:.2%}). Executing Long Straddle.")
            self.execute_option_order("CALL", "LONG", atm_node["strike"], atm_node["expiry"], 10, atm_node["call"]["premium"], atm_node["call"]["delta"], atm_node["call"]["vega"])
            self.execute_option_order("PUT", "LONG", atm_node["strike"], atm_node["expiry"], 10, atm_node["put"]["premium"], atm_node["put"]["delta"], atm_node["put"]["vega"])

        await self.perform_delta_hedge()

    async def perform_delta_hedge(self):
        net_options_delta = 0.0
        for pos in self.portfolio_positions:
            multiplier = 1.0 if pos["side"] == "LONG" else -1.0
            net_options_delta += pos["delta"] * pos["qty"] * 100 * multiplier

        targeted_underlying_shares = -net_options_delta
        self.execute_underlying_hedge(targeted_underlying_shares)
        
        portfolio_equity = self.calculate_portfolio_value()
        print(f"[VOL ARB STATS] Equity Book Val: ${portfolio_equity:.2f} | Net Delta Profile: {net_options_delta + self.underlying_shares:.4f}")


class GammaScalperAgent(BaseTraderAgent):
    async def process_market_tick(self, option_chain):
        if len(self.spot_history) < 10 or self.current_market_regime != "PANIC_VOL":
            return

        if len(self.portfolio_positions) == 0:
            atm_node = min(option_chain, key=lambda x: abs(x["strike"] - self.current_spot))
            print(f"[GAMMA SCALPER] High Panic Regime Detected. Buying High Gamma ATM Contracts.")
            self.execute_option_order("CALL", "LONG", atm_node["strike"], atm_node["expiry"], 15, atm_node["call"]["premium"], atm_node["call"]["delta"], atm_node["call"]["vega"])
            return

        current_portfolio_delta = sum(p["delta"] * p["qty"] * 100 for p in self.portfolio_positions if p["side"] == "LONG")
        
        hedge_ratio = -current_portfolio_delta
        if abs(self.underlying_shares - hedge_ratio) > 50:
            print(f"[GAMMA SCALPER] Scalping localized underlying asset price moves.")
            self.execute_underlying_hedge(hedge_ratio)
            
        print(f"[GAMMA SCALPER PORTFOLIO] MTM Value: ${self.calculate_portfolio_value():.2f}")


class StatisticalArbitrageAgent(BaseTraderAgent):
    async def process_market_tick(self, option_chain):
        if len(self.spot_history) < 25:
            return

        prices = list(self.spot_history)
        short_ema = statistics.mean(prices[-5:])
        long_ema = statistics.mean(prices[-20:])
        
        if len(self.portfolio_positions) >= 4:
            return

        if short_ema > long_ema and self.current_market_regime == "EXPANSION":
            atm_idx = min(range(len(option_chain)), key=lambda i: abs(option_chain[i]["strike"] - self.current_spot))
            if atm_idx < len(option_chain) - 1:
                lower_leg = option_chain[atm_idx]
                upper_leg = option_chain[atm_idx + 1]
                
                print(f"[STAT ARB] Bull Market Structure verified. Deploying Vertical Credit Spread.")
                self.execute_option_order("CALL", "LONG", lower_leg["strike"], lower_leg["expiry"], 5, lower_leg["call"]["premium"], lower_leg["call"]["delta"], lower_leg["call"]["vega"])
                self.execute_option_order("CALL", "SHORT", upper_leg["strike"], upper_leg["expiry"], 5, upper_leg["call"]["premium"], upper_leg["call"]["delta"], upper_leg["call"]["vega"])

        elif short_ema < long_ema and self.current_market_regime == "PANIC_VOL":
            atm_idx = min(range(len(option_chain)), key=lambda i: abs(option_chain[i]["strike"] - self.current_spot))
            if atm_idx > 0:
                upper_leg = option_chain[atm_idx]
                lower_leg = option_chain[atm_idx - 1]
                
                print(f"[STAT ARB] Operational breakdowns detected. Buying Bear Vertical Put Protection.")
                self.execute_option_order("PUT", "LONG", upper_leg["strike"], upper_leg["expiry"], 5, upper_leg["put"]["premium"], upper_leg["put"]["delta"], upper_leg["put"]["vega"])
                self.execute_option_order("PUT", "SHORT", lower_leg["strike"], lower_leg["expiry"], 5, lower_leg["put"]["premium"], lower_leg["put"]["delta"], lower_leg["put"]["vega"])

        print(f"[STAT ARB BOOK] MTM Liquidation Value: ${self.calculate_portfolio_value():.2f}")
        
class TrendFollowingAgent(BaseTraderAgent):
    async def process_market_tick(self, option_chain):
        if len(self.spot_history) < 20:
            return

        prices = list(self.spot_history)
        short_ema = statistics.mean(prices[-5:])
        long_ema = statistics.mean(prices[-20:])

        if len(self.portfolio_positions) >= 5:
            return

        if short_ema > (long_ema * 1.005):
            atm_node = min(option_chain, key=lambda x: abs(x["strike"] - self.current_spot))
            print(f"[TREND] Strong Uptrend Detected. Buying Calls.")
            self.execute_option_order("CALL", "LONG", atm_node["strike"], atm_node["expiry"], 8, atm_node["call"]["premium"], atm_node["call"]["delta"], atm_node["call"]["vega"])
            
        elif short_ema < (long_ema * 0.995):
            atm_node = min(option_chain, key=lambda x: abs(x["strike"] - self.current_spot))
            print(f"[TREND] Strong Downtrend Detected. Buying Puts.")
            self.execute_option_order("PUT", "LONG", atm_node["strike"], atm_node["expiry"], 8, atm_node["put"]["premium"], atm_node["put"]["delta"], atm_node["put"]["vega"])


class MeanReversionAgent(BaseTraderAgent):
    async def process_market_tick(self, option_chain):
        if len(self.spot_history) < 20:
            return

        prices = list(self.spot_history)[-20:]
        mean_price = statistics.mean(prices)
        stdev = statistics.stdev(prices) if len(prices) > 1 else 1.0

        upper_band = mean_price + (2 * stdev)
        lower_band = mean_price - (2 * stdev)

        if len(self.portfolio_positions) >= 3:
            return

        if self.current_spot > upper_band:
            atm_node = min(option_chain, key=lambda x: abs(x["strike"] - self.current_spot))
            print(f"[MEAN REV] Price (${self.current_spot:.2f}) pierced Upper Band. Fading the rally.")
            self.execute_option_order("PUT", "LONG", atm_node["strike"], atm_node["expiry"], 10, atm_node["put"]["premium"], atm_node["put"]["delta"], atm_node["put"]["vega"])
            
        elif self.current_spot < lower_band:
            atm_node = min(option_chain, key=lambda x: abs(x["strike"] - self.current_spot))
            print(f"[MEAN REV] Price (${self.current_spot:.2f}) pierced Lower Band. Fading the dip.")
            self.execute_option_order("CALL", "LONG", atm_node["strike"], atm_node["expiry"], 10, atm_node["call"]["premium"], atm_node["call"]["delta"], atm_node["call"]["vega"])