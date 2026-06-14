import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

plt.style.use('dark_background')
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), gridspec_kw={'height_ratios': [2, 1]})
fig.canvas.manager.set_window_title('Multi-Agent Quantitative Dashboard')

def animate(i):
    try:
        df = pd.read_csv('trading_log.csv', names=['Time', 'Agent', 'Action', 'Strike', 'Premium', 'Spot', 'Equity'])
        df['Time'] = pd.to_datetime(df['Time'])
        
        ax1.clear()
        ax2.clear()

        ax1.plot(df['Time'], df['Spot'], color='cyan', label='Underlying Asset (GBM)')
        ax1.set_title('Live Asset Trajectory & Agent Executions')
        ax1.set_ylabel('Price ($)')
        
        vol_arb = df[df['Agent'].str.contains('Vol', na=False)]
        stat_arb = df[df['Agent'].str.contains('Stat', na=False)]
        
        ax1.scatter(vol_arb['Time'], vol_arb['Spot'], color='magenta', marker='^', s=100, label='Vol Arb Execution')
        ax1.scatter(stat_arb['Time'], stat_arb['Spot'], color='lime', marker='v', s=100, label='Stat Arb Execution')
        ax1.legend(loc='upper left')

        equity_curve = df.groupby('Time')['Equity'].max()
        ax2.plot(equity_curve.index, equity_curve.values, color='gold', linewidth=2)
        ax2.set_title('System Net Liquidation Value')
        ax2.set_ylabel('Capital ($)')
        ax2.fill_between(equity_curve.index, equity_curve.values, 90000, color='gold', alpha=0.1)

        plt.tight_layout()
    except Exception as e:
        pass 

ani = FuncAnimation(fig, animate, interval=1000, cache_frame_data=False)
plt.show()