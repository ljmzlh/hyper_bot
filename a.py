import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from hyperliquid.info import Info
from hyperliquid.utils import constants
import time

# 1. 获取数据 (直接从 Hyperliquid 拿最新的 1000 根 1分钟 K线)
info = Info(constants.MAINNET_API_URL, skip_ws=True)
coin = "BTC"
interval = "1m"
print(f"正在拉取 {coin} 的 {interval} 数据...")

# candles_snapshot 需要 startTime 和 endTime (毫秒时间戳)
end_time = int(time.time() * 1000)
start_time = end_time - 1000 * 60 * 1000  # 1000 根 1分钟 K线 = 1000分钟
candles = info.candles_snapshot(coin, interval, start_time, end_time)

# 2. 清洗数据
df = pd.DataFrame(candles)
df['t'] = pd.to_datetime(df['t'], unit='ms')
df['c'] = df['c'].astype(float) # Close
df = df[['t', 'c']]

# 3. 计算指标 (Research 核心)
# A. 布林线 (20, 2)
df['SMA'] = df['c'].rolling(window=20).mean()
df['STD'] = df['c'].rolling(window=20).std()
df['Upper'] = df['SMA'] + (2 * df['STD'])
df['Lower'] = df['SMA'] - (2 * df['STD'])

# B. RSI (14)
delta = df['c'].diff()
gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
rs = gain / loss
df['RSI'] = 100 - (100 / (1 + rs))

# 4. 标记信号 (Signal)
# 逻辑：收盘价 > 上轨 AND RSI > 70
df['Signal'] = np.where((df['c'] > df['Upper']) & (df['RSI'] > 70), df['c'], np.nan)

# 5. 可视化 (Plot)
plt.figure(figsize=(14, 8))

# 子图 1: 价格 + 布林线 + 开空信号
plt.subplot(2, 1, 1)
plt.plot(df['t'], df['c'], label='Price', color='black', alpha=0.6)
plt.plot(df['t'], df['Upper'], label='Upper BB', color='green', linestyle='--')
plt.plot(df['t'], df['Lower'], label='Lower BB', color='green', linestyle='--')
plt.plot(df['t'], df['SMA'], label='Middle', color='orange', alpha=0.3)
# 标出开空点
plt.scatter(df['t'], df['Signal'], color='red', marker='v', s=100, label='Short Signal (RSI+BB)')
plt.title(f'Hyperliquid {coin} {interval}: Bollinger Mean Reversion Research')
plt.legend()
plt.grid(True)

# 子图 2: RSI
plt.subplot(2, 1, 2)
plt.plot(df['t'], df['RSI'], color='purple', label='RSI')
plt.axhline(70, color='red', linestyle='--', label='Overbought (70)')
plt.axhline(30, color='green', linestyle='--', label='Oversold (30)')
plt.legend()
plt.grid(True)

plt.tight_layout()
plt.savefig("research.png", dpi=150)
print("📊 图表已保存到 research.png")

# 6. 统计信号质量
signal_count = df['Signal'].count()
print(f"过去 1000 根K线 ({interval}) 中，共触发了 {signal_count} 次信号。")
print("请看图：红色的倒三角就是你的策略开空的位置。")
print("如果是震荡下跌行情，这些红点应该都在波段的最高点。")