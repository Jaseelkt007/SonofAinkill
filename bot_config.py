import os
from dotenv import load_dotenv

load_dotenv()

# ─── Server identity ──────────────────────────────────────────────────────────
# Set SERVER_NAME in your .env to customise the welcome messages.
SERVER_NAME = os.getenv("SERVER_NAME", "My Gaming Server")

# ─── Bot loyalty ──────────────────────────────────────────────────────────────
# The bot will defend this username when others talk badly about them.
# Set BOT_LOYALTY_TARGET in your .env to change it.
BOT_LOYALTY_TARGET = os.getenv("BOT_LOYALTY_TARGET", "admin")

# ─── Character facts (OPTIONAL) ──────────────────────────────────────────────────────────
# When a member's name/alias is mentioned the bot picks one of these lines.
# Edit the dict below to add, remove, or rename members for your own server.
CHAR_FACTS = {
    "admin": [
        "The Admin—runs the server with an iron fist 🐐. Respect.",
        "Admin? The backbone of this community, say no more 🐐."
    ],
    "ace": [
        "Ace? The clutch king—always shows up when it matters.",
        "Ace—cool under pressure; timing is everything."
    ],
    "phantom": [
        "Phantom. Lone wolf. Solo-queue specialist.",
        "Phantom—solo grinder, carries from the shadows."
    ],
    "vortex": [
        "Vortex? A legend in the making. Controller vibes.",
        "Vortex—old-school champ with new-school moves."
    ],
    "nova": [
        "OG gamer. Nova's been here since day one.",
        "Nova—the real one, always showing up 😎"
    ],
    "echo": [
        "Echo? Still finding their footing, but improving every day 😅",
        "Echo—on the grind, tutorial arc almost complete."
    ],
    "striker": [
        "Striker—our MNK sharpshooter 🎯, crosshair made of pure focus.",
        "Striker? The aim lab grinder, precision on point."
    ],
    "cipher": [
        "Cipher—resident tech brain 👨‍💻, brings the big-brain plays.",
        "Cipher? Outsmarts opponents before the match even starts 🤦."
    ],
    "blaze": [
        "Blaze—self-proclaimed pro 😏, always hyped before the match.",
        "Blaze? Loves the spotlight, ranks are catching up 😂."
    ]
}

# ─── Aliases (OPTIONAL) ──────────────────────────────────────────────────────────────────
# Maps alternate spellings / display names to their canonical key in CHAR_FACTS.
ALIASES = {
    "aceofspades": "ace",
    "striker fps": "striker",
    "the cipher": "cipher",
    "vortexgaming": "vortex"
}

# ─── Channel names ────────────────────────────────────────────────────────────
# Names of the Discord text channels the bot interacts with.
# Change these to match your server's channel names.
WELCOME_CHANNEL    = os.getenv("WELCOME_CHANNEL",  "welcome")
GENERAL_CHANNEL    = os.getenv("GENERAL_CHANNEL",  "💬-general-discussion")
CRYPTO_CHANNEL     = os.getenv("CRYPTO_CHANNEL",   "💰-crypto-alerts")

# ─── Bot behaviour ────────────────────────────────────────────────────────────
COMMAND_PREFIX      = os.getenv("COMMAND_PREFIX",     "!")
# Keyword in a message (besides a direct @mention) that makes the bot respond
BOT_TRIGGER_NAME    = os.getenv("BOT_TRIGGER_NAME",   "ainkill")
# Probability (0.0–1.0) the bot replies to a random message unprompted
RARE_TRIGGER_RATE   = float(os.getenv("RARE_TRIGGER_RATE", "0.03"))
# How long (minutes) the bot keeps conversation history active after last mention
CONTEXT_WINDOW_MINUTES = int(os.getenv("CONTEXT_WINDOW_MINUTES", "30"))

# ─── Moderation ───────────────────────────────────────────────────────────────
# Words that trigger an automatic delete + warning. Edit this list directly.
BANNED_WORDS = ["badword1", "badword2"]

SPAM_WINDOW_SECONDS   = int(os.getenv("SPAM_WINDOW_SECONDS",   "10"))  # rolling window for spam detection
SPAM_WARN_THRESHOLD   = int(os.getenv("SPAM_WARN_THRESHOLD",   "5"))   # messages before warning
SPAM_DELETE_THRESHOLD = int(os.getenv("SPAM_DELETE_THRESHOLD", "10"))  # messages before auto-delete

# ─── Bot voting poll ──────────────────────────────────────────────────────────
BOT_POLL_DURATION_SECONDS = int(os.getenv("BOT_POLL_DURATION_SECONDS", "480"))  # 8 minutes
BOT_POLL_MIN_APPROVALS    = int(os.getenv("BOT_POLL_MIN_APPROVALS",    "3"))

# ─── XP amounts (per message type) ───────────────────────────────────────────
XP_ATTACHMENT = int(os.getenv("XP_ATTACHMENT", "30"))  # image / file upload
XP_LINK       = int(os.getenv("XP_LINK",       "25"))  # message containing a URL
XP_REPLY      = int(os.getenv("XP_REPLY",      "10"))  # replying to another message
XP_MENTION    = int(os.getenv("XP_MENTION",    "5"))   # mentioning someone
XP_EMOJI      = int(os.getenv("XP_EMOJI",      "10"))  # using a custom server emoji
XP_PLAIN      = int(os.getenv("XP_PLAIN",      "10"))  # plain text message
XP_VOICE_JOIN = int(os.getenv("XP_VOICE_JOIN", "10"))  # joining a voice channel

XP_COOLDOWN_SECONDS           = int(os.getenv("XP_COOLDOWN_SECONDS",           "60"))
VOICE_REJOIN_COOLDOWN_MINUTES = int(os.getenv("VOICE_REJOIN_COOLDOWN_MINUTES", "20"))

# ─── Voice milestone XP rewards ───────────────────────────────────────────────
VOICE_MILESTONE_30MIN_XP  = int(os.getenv("VOICE_MILESTONE_30MIN_XP",  "20"))
VOICE_MILESTONE_90MIN_XP  = int(os.getenv("VOICE_MILESTONE_90MIN_XP",  "30"))
VOICE_MILESTONE_180MIN_XP = int(os.getenv("VOICE_MILESTONE_180MIN_XP", "50"))
VOICE_MILESTONE_360MIN_XP = int(os.getenv("VOICE_MILESTONE_360MIN_XP", "90"))
