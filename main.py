import asyncio
import spade
from config import AGENT_JIDS, XMPP_PASSWORD
from agents.data_providers import TickerAgent, RoundupAgent
from agents.strategies import DeltaNeutralVolArbAgent, GammaScalperAgent, StatisticalArbitrageAgent

async def main():
    ticker = TickerAgent(AGENT_JIDS["TICKER"], XMPP_PASSWORD, verify_security=False)
    roundup = RoundupAgent(AGENT_JIDS["ROUNDUP"], XMPP_PASSWORD, verify_security=False)    
    vol_arb = DeltaNeutralVolArbAgent(AGENT_JIDS["VOL_ARB"], XMPP_PASSWORD)
    
    gamma_scalp = GammaScalperAgent(AGENT_JIDS["GAMMA_SCALPER"], XMPP_PASSWORD)
    
    stat_arb = StatisticalArbitrageAgent(AGENT_JIDS["STAT_ARB"], XMPP_PASSWORD)

    await vol_arb.start(auto_register=False)
    await gamma_scalp.start(auto_register=False)
    await stat_arb.start(auto_register=False)
    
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

if __name__ == "__main__":
    spade.run(main())