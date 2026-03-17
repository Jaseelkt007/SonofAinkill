# import aiohttp
# import asyncio
# import time
# from collections import defaultdict, deque

# SYMBOLS = {
#     "BTCUSDT": "Bitcoin",
#     "SOLUSDT": "Solana"
# }

# COOLDOWN_SECONDS = 3600  # Alert every 1 hour max per coin
# MOMENTUM_THRESHOLD = 0.005  # 0.5% MA gap
# CHECK_INTERVAL = 30  # seconds between price checks

# # Adjusted window logic
# HISTORY_DURATION_MIN = 6     # how many minutes of price history to keep
# MOMENTUM_WINDOW_MIN = 3      # recent window duration
# SAMPLES_PER_MIN = int(60 / CHECK_INTERVAL)

# RECENT_COUNT = MOMENTUM_WINDOW_MIN * SAMPLES_PER_MIN     # e.g., 3 min = 6 samples
# PREVIOUS_COUNT = RECENT_COUNT                            # compare to previous 3 min
# HISTORY_SIZE = HISTORY_DURATION_MIN * SAMPLES_PER_MIN    # total buffer size


# # Internal state
# last_alert_time = {}
# price_history = defaultdict(lambda: deque(maxlen=HISTORY_SIZE))

# async def fetch_price(symbol):
#     url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
#     async with aiohttp.ClientSession() as session:
#         async with session.get(url) as resp:
#             data = await resp.json()
#             return float(data["price"])

# async def monitor_prices(bot, channel_id):
#     await bot.wait_until_ready()
#     channel = bot.get_channel(channel_id)

#     while True:
#         for symbol, name in SYMBOLS.items():
#             try:
#                 price = await fetch_price(symbol)
#                 now = time.time()
#                 price_history[symbol].append(price)

#                 if len(price_history[symbol]) >= RECENT_COUNT + PREVIOUS_COUNT:
#                     recent = list(price_history[symbol])[-RECENT_COUNT:]
#                     previous = list(price_history[symbol])[-(RECENT_COUNT + PREVIOUS_COUNT):-RECENT_COUNT]

#                     fast_ma = sum(recent) / len(recent)
#                     slow_ma = sum(previous) / len(previous)
#                     ma_gap = (fast_ma - slow_ma) / slow_ma

#                     speed_now = recent[-1] - recent[-2]
#                     speed_prev = recent[-2] - recent[-3]
#                     acceleration = speed_now - speed_prev

#                     last_sent = last_alert_time.get(symbol, 0)

#                     if (
#                         fast_ma > slow_ma and
#                         ma_gap >= MOMENTUM_THRESHOLD and
#                         acceleration > 0 and
#                         now - last_sent > COOLDOWN_SECONDS
#                     ):
#                         emoji = "📈" if speed_now > 0 else "📉"
#                         await channel.send(
#                             f"{emoji} **{name} ({symbol})** is showing early momentum!\n"
#                             f"Price: **${price:.2f}** | MA Gap: `{ma_gap*100:.2f}%` | Acceleration: `{acceleration:.4f}`"
#                         )
#                         last_alert_time[symbol] = now

#             except Exception as e:
#                 print(f"[Crypto Monitor] Error for {symbol}: {e}")

#         await asyncio.sleep(CHECK_INTERVAL)
