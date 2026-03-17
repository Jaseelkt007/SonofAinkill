# from services.crypto_analysis.crypto_momentum import fetch_price
# from services.search_engine.gaming_assistant import search_tavily  # adjust if filename is different
# import textwrap
# import google.generativeai as genai
# from datetime import datetime
# from services.crypto_analysis.tech_analyzer import analyze_technical

# SYMBOL_MAP = {
#     "BTC": "BTCUSDT",
#     "SOL": "SOLUSDT"
# }

# from datetime import datetime, timedelta

# def collect_news_context(refined_queries: dict):
#     context = ""
#     two_days_ago = datetime.utcnow() - timedelta(days=2)

#     for topic, query in refined_queries.items():
#         results = search_tavily(query)
#         if not results:
#             continue

#         results = sorted(results, key=lambda x: x.get("score", 0), reverse=True)

#         # Filter based on publish date
#         recent_results = []
#         for res in results:
#             published = res.get("published", None)
#             if published:
#                 try:
#                     published_dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
#                     if published_dt >= two_days_ago:
#                         recent_results.append(res)
#                 except Exception as e:
#                     print(f"Failed to parse published date: {e}")
#             else:
#                 recent_results.append(res)  # allow undated results

#         if not recent_results:
#             continue

#         context += f"\n### {topic} Insights:\n"
#         for res in recent_results[:2]:
#             snippet = res.get("content", "")
#             url = res.get("url", "")
#             if snippet:
#                 context += f"- {snippet} [Source]({url})\n"

#     return context or "No recent relevant news found."



# def generate_topics(symbol):
#     date_str = datetime.utcnow().strftime("%B %d %Y")  # e.g., July 23 2025
#     topic_queries = {
#         "Price Action": f"{symbol} price breakout resistance support {date_str}",
#         "Sentiment": f"{symbol} crypto news whale movement market reaction {date_str}",
#         "Regulation": f"{symbol} regulation ETF SEC approval {date_str}",
#         "On-Chain": f"{symbol} on-chain activity miner behavior netflow {date_str}"
#     }
#     return topic_queries


# def build_analysis_prompt(symbol, price, full_context, tech_summary):
#     today = datetime.utcnow().strftime("%A, %d %B %Y at %H:%M UTC")
#     return textwrap.dedent(f"""
# You are a highly skilled crypto market analyst.

# 🗓️ Today is **{today}**. Use this to determine if news is recent or outdated.

# Analyze the market for **{symbol}** using the information below.

# 💰 Current Price: **${price:.2f}**

# {full_context}

# 🧪 **Technical Analysis**
# {tech_summary}

# Based on this:
# 1. 🔮 Give a short-term prediction (1–2 days)
# 2. 🧠 Estimate overall market sentiment (bullish / bearish / neutral)
# 3. ✅ Recommend a trade action (LONG / SHORT / WAIT) and **embed a confidence score (1–10)** in the same line. Use a decimal (e.g., "LONG with 8.3/10 confidence") and explain why.
# 4. 📌 Highlight any recent news or chart patterns influencing your call

# Respond in clean **Markdown** format.
# """)


# async def generate_crypto_summary(symbol: str):
#     if symbol not in SYMBOL_MAP:
#         return f"⚠️ Invalid coin: `{symbol}`. Supported: BTC, SOL"

#     binance_symbol = SYMBOL_MAP[symbol]
#     price = await fetch_price(binance_symbol)

#     # Tavily news fetch
#     topics = generate_topics(symbol)
#     context = collect_news_context(topics) if topics else "No recent articles found."
#     tech_summary = await analyze_technical(binance_symbol, interval="1d")
#     print(f"Generated technical summary for {symbol}:\n{tech_summary}")

#     # Gemini prompt
#     prompt = build_analysis_prompt(symbol, price, context,tech_summary)
    
#     try:
#         model = genai.GenerativeModel(model_name='gemini-2.0-flash')
#         response = model.generate_content(prompt, generation_config={"max_output_tokens": 2000})
#         return f"📊 **{symbol} Market Analysis**:\n💰 Price: `${price:.2f}`\n\n" + response.text.strip()
#     except Exception as e:
#         print("Gemini error:", e)
#         return "⚠️ Failed to generate analysis right now."
