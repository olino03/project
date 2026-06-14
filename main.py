import asyncio
import spade
from config import AGENT_JIDS, XMPP_PASSWORD
from agents.data_providers import TickerAgent, RoundupAgent
from agents.strategies import DeltaNeutralVolArbAgent, GammaScalperAgent, StatisticalArbitrageAgent, TrendFollowingAgent, MeanReversionAgent

async def main():
    ticker = TickerAgent(AGENT_JIDS["TICKER"], XMPP_PASSWORD, verify_security=False)
    roundup = RoundupAgent(AGENT_JIDS["ROUNDUP"], XMPP_PASSWORD, verify_security=False)    
    
    vol_arb = DeltaNeutralVolArbAgent(AGENT_JIDS["VOL_ARB"], XMPP_PASSWORD)
    gamma_scalp = GammaScalperAgent(AGENT_JIDS["GAMMA_SCALPER"], XMPP_PASSWORD)
    stat_arb = StatisticalArbitrageAgent(AGENT_JIDS["STAT_ARB"], XMPP_PASSWORD)
    trend = TrendFollowingAgent(AGENT_JIDS["TREND_FOLLOWER"], XMPP_PASSWORD)
    mean_rev = MeanReversionAgent(AGENT_JIDS["MEAN_REVERSION"], XMPP_PASSWORD)

    await vol_arb.start(auto_register=False)
    await gamma_scalp.start(auto_register=False)
    await stat_arb.start(auto_register=False)
    await trend.start(auto_register=False)
    await mean_rev.start(auto_register=False)
    
    await asyncio.sleep(1.5)

    await ticker.start(auto_register=False)
    await roundup.start(auto_register=False)

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await ticker.stop()
        await roundup.stop()
        await vol_arb.stop()
        await gamma_scalp.stop()
        await stat_arb.stop()
        await trend.stop()
        await mean_rev.stop()

if __name__ == "__main__":
    spade.run(main())