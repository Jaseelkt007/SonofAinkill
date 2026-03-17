# import aiohttp
# import numpy as np
# np.NaN = np.nan
# import pandas as pd
# # import pandas_ta as ta
# import textwrap
# import google.generativeai as genai

# # Gemini setup (optional if already configured globally)
# # genai.configure(api_key=GEMINI_API_KEY)

# # Fetch historical OHLCV data from Binance
# async def fetch_ohlcv(symbol: str, interval: str = "1d", limit: int = 50):
#     url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
#     async with aiohttp.ClientSession() as session:
#         async with session.get(url) as resp:
#             raw_data = await resp.json()
#             return [
#                 {
#                     "time": item[0],
#                     "open": float(item[1]),
#                     "high": float(item[2]),
#                     "low": float(item[3]),
#                     "close": float(item[4]),
#                     "volume": float(item[5])
#                 }
#                 for item in raw_data
#             ]

# # Calculate TA indicators using pandas-ta
# def compute_indicators(data: list):
#     df = pd.DataFrame(data)
#     df["time"] = pd.to_datetime(df["time"], unit="ms")
#     df.set_index("time", inplace=True)

#     df["ma20"] = ta.sma(df["close"], length=20)
#     df["ma50"] = ta.sma(df["close"], length=50)
#     df["rsi"] = ta.rsi(df["close"], length=14)

#     last_row = df.dropna().iloc[-1]

#     trend = "uptrend" if last_row["ma20"] > last_row["ma50"] else "downtrend"
#     rsi_signal = "overbought" if last_row["rsi"] > 70 else "oversold" if last_row["rsi"] < 30 else "neutral"

#     return {
#         "last_close": round(last_row["close"], 2),
#         "ma20": round(last_row["ma20"], 2),
#         "ma50": round(last_row["ma50"], 2),
#         "rsi": round(last_row["rsi"], 2),
#         "trend": trend,
#         "rsi_signal": rsi_signal
#     }

# # Build Gemini prompt for TA
# def build_tech_prompt(symbol, interval, data):
#     return textwrap.dedent(f"""
# You're a crypto technical analysis expert.

# Analyze the technical state of **{symbol}** on the **{interval}** chart using the following data:

# - Current Price: ${data['last_close']}
# - 20-period Moving Average: ${data['ma20']}
# - 50-period Moving Average: ${data['ma50']}
# - RSI: {data['rsi']} ({data['rsi_signal']})
# - Trend direction: {data['trend']}

# Give a technical summary that includes:
# 1. Strength of the trend
# 2. Risk level (based on RSI or MA crossovers)
# 3. Trade action suggestion (LONG / SHORT / WAIT) with 1-line justification
# 4. Confidence score (1–10)

# Respond in **Markdown** format.
# """)

# # Run TA + Gemini analysis
# async def analyze_technical(symbol: str, interval="1d"):
#     try:
#         ohlcv = await fetch_ohlcv(symbol, interval)
#         indicators = compute_indicators(ohlcv)
#         prompt = build_tech_prompt(symbol, interval, indicators)

#         model = genai.GenerativeModel(model_name='gemini-2.0-flash')
#         response = model.generate_content(prompt, generation_config={"max_output_tokens": 512})
#         return response.text.strip()
#     except Exception as e:
#         print("Technical analysis error:", e)
#         return "⚠️ Failed to generate technical analysis."
