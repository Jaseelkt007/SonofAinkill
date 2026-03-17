# Son of AinKill — Discord Bot

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![discord.py](https://img.shields.io/badge/discord.py-2.x-5865F2?style=flat&logo=discord&logoColor=white)
![License](https://img.shields.io/badge/License-Apache%202.0-green?style=flat)
![Gemini](https://img.shields.io/badge/AI-Gemini-8E75B2?style=flat&logo=google&logoColor=white)
![Perplexity](https://img.shields.io/badge/Search-Perplexity-20808D?style=flat)
![Stability AI](https://img.shields.io/badge/Images-Stability%20AI-yellow?style=flat)

A feature-rich Discord bot with an XP/rank system, AI-powered web search, image generation, personal chat, and advanced server moderation. Built with Python and discord.py.

Licensed under the **[Apache License 2.0](LICENSE)**.

---

## Features

### XP & Rank System
Members earn XP automatically by participating in the server. XP is tracked per user in a PostgreSQL database and persists across bot restarts.

**XP sources:**

| Activity | XP (default) |
|---|---|
| Plain text message | 10 |
| Message with image/file | 30 |
| Message with a link | 25 |
| Replying to a message | 10 |
| Mentioning someone | 5 |
| Using a custom server emoji | 10 |
| Joining a voice channel | 10 |
| 30 min in voice | 20 |
| 90 min in voice | 30 |
| 180 min in voice | 50 |
| 360 min in voice | 90 |

A 60-second cooldown applies between XP gains per user. Voice channel rejoins have a separate 20-minute cooldown.

**Rank ladder (17 tiers):**

| Rank | XP Required |
|---|---|
| Bronze 1–3 | 0 / 100 / 200 |
| Silver 1–3 | 400 / 600 / 800 |
| Gold 1–3 | 1500 / 2000 / 2500 |
| Platinum 1–3 | 3500 / 5000 / 7000 |
| Diamond 1–3 | 8000 / 9000 / 10000 |
| Master 1–3 | 11000 / 12300 / 15100 |
| Apex Predator | 17000 |

On rank-up the bot sends a DM to the user and announces in the general channel with a generated profile card image. Master 3 and Apex Predator have special announcement messages.

Rank XP thresholds are defined in `services/rank_system/xp_system.py`.

### Commands

| Command | Description |
|---|---|
| `!profile` | Shows your profile card — avatar, current rank, XP progress bar |
| `!comp [@user]` | Shows your rank (or another user's rank) |
| `!rank` | Top 10 XP leaderboard |
| `!ask <question>` | AI-powered web search via Perplexity API |
| `!ask` (reply) | Ask a question with context from the message you're replying to (supports images) |
| `!generate <prompt>` | Generate an image using Stability AI |
| `!crypto [BTC\|SOL]` | Crypto market analysis (restricted to the crypto channel) |
| `!help` | Lists all commands |

### AI Personal Chat
The bot responds when directly @mentioned, when its trigger name is typed, or randomly at a low probability. Responses are context-aware using:
- A rolling 30-message per-channel history
- Pinned messages from the channel as a lightweight knowledge base (Jaccard similarity RAG)
- Per-member character facts (configurable in `bot_config.py`)

Language detection is built in — the bot replies in English for English input and Malayalam for Manglish input.

### Web Search (`!ask`)
Uses the Perplexity API (`sonar-pro` model). Features:
- Query safety classification (blocks NSFW, violent, illegal content)
- Automatic model routing based on query complexity
- Context from replied-to messages and images
- Safe fallback responses

### Image Generation (`!generate`)
Uses Stability AI. Features:
- Prompt refinement via Gemini before sending to Stability AI
- Safety filter for inappropriate prompts
- 10-second per-user cooldown
- Up to 9 Stability AI keys in rotation to handle rate limits

### Moderation
- **Banned words** — messages containing configured words are deleted and the user receives a warning (AI-generated in Malayalam at 70% probability)
- **Spam detection** — users sending more than 5 messages in 10 seconds receive a funny warning; more than 10 triggers auto-delete
- **Bot voting** — when a new bot joins, the bot posts a poll in the general channel; the new bot is kicked if it does not receive at least 3 approvals or if rejections outnumber approvals within 8 minutes

### Welcome System
When a member joins the bot sends a welcome message to the `welcome` channel and a DM to the new member.

---

## Self-Hosting

### Requirements

- Python 3.10+
- PostgreSQL database (or SQLite for local testing — see below)
- A Discord bot application with **Message Content Intent** and **Server Members Intent** enabled

### Discord Bot Setup

1. Go to [discord.com/developers/applications](https://discord.com/developers/applications) and create a new application.
2. Under **Bot**, enable **Message Content Intent** and **Server Members Intent**.
3. Copy the bot token — this is your `BOT_TOKEN`.
4. Under **OAuth2 → URL Generator**, select scopes `bot` + `applications.commands` and grant permissions: `Send Messages`, `Read Message History`, `Manage Messages`, `Kick Members`, `Add Reactions`, `Attach Files`, `Embed Links`.
5. Use the generated URL to invite the bot to your server.

### Installation

```bash
git clone https://github.com/your-username/discordbots.git
cd discordbots
pip install -r requirements.txt
```

### Configuration

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

#### Required keys

| Variable | Description | Where to get it |
|---|---|---|
| `BOT_TOKEN` | Discord bot token | Discord Developer Portal |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASS` | PostgreSQL credentials | Your database host |
| `GEMINI_API_KEY` | Google Gemini API key | [aistudio.google.com](https://aistudio.google.com) |
| `PPL_API_KEY` | Perplexity API key (for `!ask`) | [perplexity.ai](https://www.perplexity.ai/settings/api) |
| `STABILITY_API_KEY_1` | Stability AI key (for `!generate`) | [platform.stability.ai](https://platform.stability.ai) |

#### Optional keys

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | Alternative LLM provider |
| `TAVILY_API_KEY` | Alternative search backend |
| `YOUTUBE_API_KEY` | YouTube search |
| `HUGGINGFACE_API_KEY` | HuggingFace models |
| `STABILITY_API_KEY_2` … `_9` | Additional Stability AI keys for rate-limit rotation |

#### LLM provider

The bot defaults to Gemini (`gemini-2.5-flash`). To switch to OpenAI (`gpt-4o`):

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key
```

You can also override per feature:

```env
PERSONAL_CHAT_PROVIDER=openai
GAMING_ASSISTANT_PROVIDER=gemini
```

### Running

```bash
python main.py
```

The bot also starts a small Flask web server on port 8080 (`GET /`). This is used to keep the process alive on platforms like Render or Railway that require an HTTP endpoint.

### Using SQLite instead of PostgreSQL

For local development you can use the built-in SQLite backend. In `main.py`, replace:

```python
from src.database.database_postgres import get_user_xp, update_user_xp, init_db
```

with:

```python
from src.database.database import get_user_xp, update_user_xp, init_db
```

A `xp_data.db` file will be created automatically. Migration scripts are included if you later want to move data to PostgreSQL:

```bash
python migrate_sqlite_to_postgres.py
python migrate_postgres_to_sqlite.py  # reverse
```

---

## Customisation

### Channel names

The bot looks up channels by name. Set these in `.env` (or edit `bot_config.py`) to match your server:

```env
WELCOME_CHANNEL=welcome
GENERAL_CHANNEL=general
CRYPTO_CHANNEL=crypto-alerts
```

### Bot trigger name

The keyword that makes the bot respond in chat (in addition to direct @mentions):

```env
BOT_TRIGGER_NAME=yourbotname
```

### Banned words

Edit `BANNED_WORDS` directly in `bot_config.py`:

```python
BANNED_WORDS = ["word1", "word2"]
```

### Member character facts

The bot can recognise your server's members by username and include personalised context in chat responses. Edit `CHAR_FACTS` and `ALIASES` in `bot_config.py`:

```python
CHAR_FACTS = {
    "alice": ["Alice—the strategy queen 👑.", "Alice? Always three steps ahead."],
    "bob":   ["Bob—the clutch master 🎯.",   "Bob? Calm under pressure."],
}

ALIASES = {
    "ali": "alice",
}
```

Set `BOT_LOYALTY_TARGET` to the username the bot should loyally defend:

```env
BOT_LOYALTY_TARGET=alice
```

### XP tuning

All XP values, cooldowns, and voice milestones can be set in `.env`:

```env
XP_PLAIN=10
XP_ATTACHMENT=30
XP_COOLDOWN_SECONDS=60
VOICE_REJOIN_COOLDOWN_MINUTES=20
VOICE_MILESTONE_30MIN_XP=20
```

To change rank thresholds, edit the `thresholds` list in `services/rank_system/xp_system.py`.

### Spam & poll settings

```env
SPAM_WARN_THRESHOLD=5
SPAM_DELETE_THRESHOLD=10
SPAM_WINDOW_SECONDS=10
BOT_POLL_DURATION_SECONDS=480
BOT_POLL_MIN_APPROVALS=3
```

---

## Required Discord Channel Names (defaults)

The bot expects these channels to exist in your server. Names are configurable via `.env`:

| Purpose | Default name |
|---|---|
| Welcome new members | `welcome` |
| Rank-up announcements, bot poll | `💬-general-discussion` |
| Crypto analysis | `💰-crypto-alerts` |

---

## Project Structure

```
main.py                          # Bot entry point — all commands and event handlers
bot_config.py                    # All tunable settings (edit this to customise)
.env                             # Your secrets (never commit this)
.env.example                     # Template for .env
requirements.txt
services/
  llm_service.py                 # Unified Gemini / OpenAI interface
  personal_chat/personal_chat.py # Context-aware chat with RAG from pinned messages
  search_engine/
    gaming_assistant.py          # !ask command handler
    search_router.py             # Query safety classification and model routing
    perplexity_api.py            # Perplexity API wrapper
  image_generation/
    image_generator.py           # Stability AI image generation
  rank_system/
    xp_system.py                 # Rank thresholds and XP logic
    profilecard.py               # PIL profile card generation
  crypto_analysis/               # BTC/SOL price monitoring (optional)
src/database/
  database_postgres.py           # PostgreSQL backend (default)
  database.py                    # SQLite backend (local dev)
assets/                          # Profile card background images (per rank tier)
```

---

## Contributing

Contributions are welcome — bug reports, feature suggestions, and pull requests.
Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting anything.

## License

Copyright 2026 Mohammed Jaseel Kunnthodika

Licensed under the [Apache License, Version 2.0](LICENSE). You may use, modify, and distribute this project freely, provided you retain the copyright notice and license in all copies or derivative works.

## Author

**Mohammed Jaseel Kunnthodika**

[![GitHub](https://img.shields.io/badge/GitHub-Jaseelkt007-181717?style=flat&logo=github&logoColor=white)](https://github.com/Jaseelkt007)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-jaseelkt-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/jaseelkt/)

Originally built as a private bot for a gaming community. Open-sourced under the Apache License 2.0 so others can run and adapt it for their own servers.
