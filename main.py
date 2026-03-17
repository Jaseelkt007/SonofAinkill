import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from flask import Flask
from threading import Thread
from services.rank_system.xp_system import can_gain_xp, get_rank_from_xp , get_next_xp_threshold
# from database import init_db, get_user_xp, update_user_xp  #use this for sqlite3 database
from src.database.database_postgres import get_user_xp, update_user_xp, init_db
from datetime import datetime , timedelta , timezone
from services.rank_system.profilecard import generate_profile_card
from PIL import ImageColor
from services.search_engine.gaming_assistant import ask_question
from services.llm_service import analyze_image_with_query
from services.image_generation.image_generator import refine_prompt, generate_image , can_generate_image
from io import BytesIO # To handle binary data in memory(RAM) with needing to save to disk
from discord.ext.commands import CommandOnCooldown, cooldown, BucketType
import asyncio
import random
from collections import defaultdict , deque
from services.personal_chat.personal_chat import personal_chat ,rag_retrieve, build_kb_from_pins
from bot_config import (
    SERVER_NAME, BOT_LOYALTY_TARGET,
    WELCOME_CHANNEL, GENERAL_CHANNEL, CRYPTO_CHANNEL,
    COMMAND_PREFIX, BOT_TRIGGER_NAME, RARE_TRIGGER_RATE, CONTEXT_WINDOW_MINUTES,
    BANNED_WORDS,
    SPAM_WINDOW_SECONDS, SPAM_WARN_THRESHOLD, SPAM_DELETE_THRESHOLD,
    BOT_POLL_DURATION_SECONDS, BOT_POLL_MIN_APPROVALS,
    XP_ATTACHMENT, XP_LINK, XP_REPLY, XP_MENTION, XP_EMOJI, XP_PLAIN, XP_VOICE_JOIN,
    XP_COOLDOWN_SECONDS, VOICE_REJOIN_COOLDOWN_MINUTES,
    VOICE_MILESTONE_30MIN_XP, VOICE_MILESTONE_90MIN_XP,
    VOICE_MILESTONE_180MIN_XP, VOICE_MILESTONE_360MIN_XP,
)
from services.llm_service import _generate_gemini
# from services.crypto_analysis.crypto_momentum import monitor_prices
# from services.crypto_analysis.crypto_analysis import generate_crypto_summary
 
init_db() # Call once at the bot start

# Keep-alive web server to prevent from sleeping
app = Flask('') # Creates a small web server

# Per-channel rolling context (very small, CPU-friendly)
CHANNEL_CONTEXT = {}  # channel_id -> deque(maxlen=30)

@app.route('/')
def home(): # Handles home page / requests (like browser visits)
    return "Bot is running!"


def run_web():
    app.run(host='0.0.0.0', port=8080) # Starts the server on port 8080


def keep_alive():
    Thread(target=run_web).start() #Runs the server in the background, so bot can run alongside


# Load bot token from .env file
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Global dictionary
    # Map now rank to emojies names:
rank_to_emoji = {
    "Bronze 1": "bronze",
    "Bronze 2": "bronze",
    "Bronze 3": "bronze",
    "Silver 1": "silver",
    "Silver 2": "silver",
    "Silver 3": "silver",
    "Gold 1": "gold",
    "Gold 2": "gold",
    "Gold 3": "gold",
    "Platinum 1": "platinum",
    "Platinum 2": "platinum",
    "Platinum 3": "platinum",
    "Diamond 1": "diamond",
    "Diamond 2": "diamond",
    "Diamond 3": "diamond",
    "Master": "master",
    "Apex Predator": "APEX_predator",
}

funny_warnings = [
    "😤 Oi {mention}, typing machine ah? Brake edaaa! 😅",
    "🫢 Chill {mention}, server aanallo not telegram!",
    "👀 {mention}, you okay? You typing like your life depends on it!",
    "🛑 Slow down {mention}, my circuits are melting 🔥",
    "😤 Yada മോനെ {mention}, ഇത്രയെന്താടാ തല കറക്കുന്ന പോലെ ടൈപ്പ് ചെയ്യുനേ? 🫵😡",
    "🗯️ {mention}, നിനക്കൊന്നും പറഞ്ഞ് മനസ്സിലാവില്ലേ bloody shit ah?! 😤",
    "🤯 {mention}, തള്ളിയടിക്കുന്ന ചാറ്റ് കാണുമ്പോൾ തന്നെ server കത്തുന്നു 🔥",
    "🫣 {mention}, പൈങ്കിളി ലെഖനം എഴുതുന്നേ പോലെ അത്രെന്താ ഡയലോഗ്? 😤",
    "😡 നിനക്ക് typing class ആണോ ഇവിടെ? സുഖം ആണോ {mention}?",
    "🔥 {mention}, brake ഇട്ടോ മോനുസേ... അടിപൊളി ആയാലും ഇനി മതിയാകൂ 😤",
]

# define which "intents" (type of events) your bot can access
# Intents.default() gives you basic intents, but we add members=True for on_memeber_join to work
intents = discord.Intents.default()
intents.members = True # Required to receive member join events
intents.message_content = True # let the bot to see the message content

# Create bot object, with a prefix (!) and the specified intents
bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)
bot.remove_command("help")  # Remove the existing help command to add new custom command lines

user_message_timestamps = defaultdict(list)  # user_id -> list of message times
last_bot_mention_time = defaultdict(lambda: datetime.min) # key: channel_id

# This event runs when the bot has successfully connected to Discord
@bot.event
async def on_ready():
    print(f"{bot.user} is now online and ready!")
    for guild in bot.guilds:
        print(f"Connected to guild: {guild.name}")

        # Try to find the 'welcome' text channel
        welcome_channel = discord.utils.get(guild.text_channels, name=WELCOME_CHANNEL)

        if welcome_channel:
            print(f"✅ Found 'welcome' channel in {guild.name}: {welcome_channel.name}")
        else:
            print(f"❌ 'welcome' channel not found in {guild.name}")

    # ✅ Start momentum tracking in crypto-alerts channel
    crypto_channel = discord.utils.get(bot.get_all_channels(), name=CRYPTO_CHANNEL)
    if crypto_channel:
        bot.loop.create_task(monitor_prices(bot, crypto_channel.id))
    else:
        print("⚠️ crypto-alerts channel not found. Momentum tracking not started.")

@bot.command()
@cooldown(1, 15, BucketType.user)
async def crypto(ctx, *, coin=None):
    if ctx.channel.name != CRYPTO_CHANNEL:
        await ctx.send(f"⚠️ You can only use `!crypto` in the #{CRYPTO_CHANNEL} channel.")
        return

    coin = coin.upper() if coin else None

    if coin is None:
        await ctx.send("🧠 Generating full market analysis for **BTC** and **SOL**... please wait.")
        btc = await generate_crypto_summary("BTC")
        sol = await generate_crypto_summary("SOL")
        await ctx.send(btc[:1900])
        await ctx.send(sol[:1900])
    else:
        if coin not in ["BTC", "SOL"]:
            await ctx.send("⚠️ Only `BTC` and `SOL` are supported right now.")
            return
        await ctx.send(f"🔍 Analyzing {coin} market, please wait...")
        response = await generate_crypto_summary(coin)
        await ctx.send(response[:1900])


# This event triggers when a new member joins the server
@bot.event
async def on_member_join(member):
    print(f"New member joined: {member.display_name}")  # Debug line
    # Find the channel named 'welcome' in the server
    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL)
    if channel:
        await channel.send(
            f"Hey {member.mention}, welcome to **{SERVER_NAME}** server!!")
    else:
        print("Welcome channel not found.")
    # Try sending a DM
    try:
        await member.send(f"👋 Welcome to {SERVER_NAME} server, {member.name}!")
    except:
        print("Couldn't send DM.")
     
    if member.bot:
        await start_bot_poll(member)

# Poll for bot addition:
async def start_bot_poll(bot_member):
    channel = discord.utils.get(bot_member.guild.text_channels, name=GENERAL_CHANNEL)
    if not channel:
        print("Moderation channel not found.")
        return

    poll_message = await channel.send(
        f"👑 Hear ye, hear ye! A new bot, **{bot_member.name}**, seeks entry into the kingdom!\n\n"
        "Raise thy seal of approval with ✅, or cast it into exile with ❌.\n\n"
        "📜 The law is clear:\n"
        "• Need majoriy approval are required for the bot to remain.\n"
        "• But beware! Should the votes of rejection outnumber support, exile shall be swift.\n\n"
        "Let the will of the realm be known within 8 minutes!"
    )
    await poll_message.add_reaction("✅")
    await poll_message.add_reaction("❌")

    await asyncio.sleep(BOT_POLL_DURATION_SECONDS)

    message = await channel.fetch_message(poll_message.id)

    approve_count = 0
    reject_count = 0

    for reaction in message.reactions:
        if str(reaction.emoji) == "✅":
            approve_count = reaction.count - 1
        elif str(reaction.emoji) == "❌":
            reject_count = reaction.count - 1

    # 👑 Final Decision Rules:

    # 1. Rejected by majority or not enough support
    if approve_count < BOT_POLL_MIN_APPROVALS or reject_count > approve_count:
        await channel.send(
            f"👑 The council has reviewed the case of **{bot_member.name}**.\n"
            f"Verdict: Exile!\n"
            f"❌ Not enough support ({approve_count}✅) or too many objections ({reject_count}❌).")
        try:
            await bot_member.kick(reason="Rejected or insufficient approval")
        except discord.Forbidden:
            await channel.send("⚠️ I lack the royal power to exile this bot.")
        return

    # 2. Approved
    await channel.send(
        f"✅ The realm has spoken! **{bot_member.name}** may remain, supported by {approve_count} brave souls.")


@bot.event
async def on_message(message):
    if message.author == bot.user:
        # Still log bot messages into context (so the model sees its last answer)
        chq = CHANNEL_CONTEXT.setdefault(message.channel.id, deque(maxlen=30))
        chq.appendleft({
            "role": "assistant",
            "name": message.author.display_name,
            "content": message.content[:400]
        })
        return

    if message.author.bot:
        return

    # Always append user msg to small rolling buffer
    chq = CHANNEL_CONTEXT.setdefault(message.channel.id, deque(maxlen=30))
    chq.appendleft({
        "role": "user",
        "name": message.author.display_name,
        "content": message.content[:400]
    })
    
    user_id = message.author.id
    general_channel = discord.utils.get(message.guild.text_channels, name=GENERAL_CHANNEL) \
                  or message.channel


    # Message back if someone mension bot
    mentioned_bot = bot.user in message.mentions
    mentions_name = BOT_TRIGGER_NAME in message.content.lower()
    rare_trigger = random.random() < RARE_TRIGGER_RATE
    
    # Skip personal_chat if message starts with !ask command
    is_ask_command = message.content.strip().startswith("!ask")

    if (mentioned_bot or mentions_name or rare_trigger) and not is_ask_command:
        
        channel_id = message.channel.id
        now = datetime.utcnow()
        then = last_bot_mention_time[channel_id]
        include_history = (now - then) < timedelta(minutes=CONTEXT_WINDOW_MINUTES)
        last_bot_mention_time[channel_id] = now  # update timestamp

        # refresh KB from pins (cheap)
        await build_kb_from_pins(message.channel)

        # choose a very small recent slice
        context_limit = 12 if include_history else 4
        recent_context = list(CHANNEL_CONTEXT[message.channel.id])[:context_limit]

        # lite RAG from pins
        memory_snippets = rag_retrieve(message.content, message.guild.id, k=3)
            
        try:
            reply = personal_chat(
                query=message.content,
                user_name=message.author.display_name,
                recent_context=recent_context,
                memory_snippets=memory_snippets
            )
            reply = (reply or "").strip()
            await message.channel.send(reply)
            if not reply:
                reply = "Hmm… not sure. Say it another way?"
                await message.channel.send(reply[:800])
        except Exception as e:
            print("Error generating angry response:" ,e)
            await message.channel.send("Brain lag 😵 — try again in a sec.")
    now = datetime.utcnow()

    user_message_timestamps[user_id].append(now)

    # Keep only timestamps within the spam detection window
    user_message_timestamps[user_id] = [
        t for t in user_message_timestamps[user_id] if (now - t).total_seconds() <= SPAM_WINDOW_SECONDS
    ]
    count = len(user_message_timestamps[user_id])
    if count > SPAM_DELETE_THRESHOLD:
        await message.delete()
    elif count > SPAM_WARN_THRESHOLD:
        msg = random.choice(funny_warnings).replace("{mention}", message.author.mention)
        await message.channel.send(msg)

    print(f"Message received: {message.content}")  #  for debugging
    content = message.content.lower()

    for word in banned_words:
        if word.lower() in content:
            try:
                await message.delete()
            except Exception as e:
                print(f"Delete failed: {e}")
                return

            try:
                if random.random() < 0.7:  # faster than random.choices
                    ban_prompt = (
                        f"Respond in Malayalam with exactly one sentence. "
                        f"Clearly say that such words are not allowed and ask the user "
                        f"{message.author.mention} to remain calm and polite. "
                        f"Keep it respectful and concise."
                    )
                    respond_bot = _generate_gemini(ban_prompt)
                    respond_bot = str(respond_bot).strip()

                    if respond_bot:
                        await message.channel.send(respond_bot)
                else:
                    await message.channel.send(
                        "Onn nirthada ith, yand scenath ith, anakonnum vere panionnumilla"
                    )

            except Exception as e:
                print(f"Error generating ban response: {e}")

            return


    # ✅ XP GAIN + RANK HANDLING
    if can_gain_xp(user_id, XP_COOLDOWN_SECONDS):
        old_data = get_user_xp(user_id)  # (xp, level) or None
        old_xp = old_data[0] if old_data else 0
        old_rank = old_data[1] if old_data else "Bronze 1"

        # Fixed XP assignment based on message type
        if message.attachments: # Image or file upload
            xp_gain = XP_ATTACHMENT
        elif "http://" in message.content or "https://" in message.content: # Link sharing
            xp_gain = XP_LINK
        elif message.reference: # Replying to another message
            xp_gain = XP_REPLY
        elif message.mentions: # Mentioning someone
            xp_gain = XP_MENTION
        elif any(str(emoji) in message.content for emoji in bot.emojis): # Using custom emojis (optional)
            xp_gain = XP_EMOJI
        else:
            xp_gain = XP_PLAIN  # plain message

        new_xp = old_xp + xp_gain

        new_rank = get_rank_from_xp(new_xp)

        update_user_xp(user_id, new_xp, new_rank)
        print(f"✅ {message.author.name} gained 10 XP → {new_xp} XP, Rank: {new_rank}")

        # 🎉 Send DM if user is new (first message)
        if not old_data or old_xp ==0:
            try:
                username = message.author.display_name
                avatar_url = message.author.display_avatar.url
                # next_xp = ((new_xp // 500) + 1) * 500
                next_xp = get_next_xp_threshold(new_xp)

                # emoji_name = rank_to_emoji.get(new_rank)
                # badge_image_url = None
                # if emoji_name:
                #     for emoji in message.guild.emojis:
                #         if emoji.name == emoji_name:
                #             badge_image_url = emoji.url
                #             break

                profile_buffer = generate_profile_card(username, new_xp, next_xp, new_rank, avatar_url)
                file_1 = discord.File(fp=profile_buffer, filename="profile_card.png")
                # RESET the buffer before reuse

                await message.author.send(
                    f"🎉 You’ve earned your first XP, {username}! "
                    f"You’ve been ranked **{new_rank}** — keep chatting to level up!",
                    file=file_1
                )

                profile_buffer_2 = generate_profile_card(username, new_xp, next_xp, new_rank, avatar_url)
                file_2 = discord.File(fp=profile_buffer_2, filename="profile_card.png")
                # Send to general channel
                await general_channel.send(
                    f"🏅 {message.author.mention} just earned your **{new_rank}**! Show them some love 🎉",
                    file=file_2
                )
                print(f"📬 First rank DM sent to {username}")
            except Exception as e:
                print(f"⚠️ Couldn't send DM to {message.author.name}: {e}")

        # 🥇 Send level-up DM if rank changed
        elif new_rank != old_rank:
            try:
                username = message.author.display_name
                avatar_url = message.author.display_avatar.url
                # next_xp = ((new_xp // 500) + 1) * 500
                next_xp = get_next_xp_threshold(new_xp)

                # emoji_name = rank_to_emoji.get(new_rank)
                # badge_image_url = None
                # if emoji_name:
                #     for emoji in message.guild.emojis:
                #         if emoji.name == emoji_name:
                #             badge_image_url = emoji.url
                #             break

                profile_buffer = generate_profile_card(username, new_xp, next_xp, new_rank, avatar_url)
                file_1 = discord.File(fp=profile_buffer, filename="profile_card.png")
                
             # Send to general channel
                await general_channel.send(
                    f"🏅 {message.author.mention} just ranked up to **{new_rank}**! Show them some love 🎉",
                    file=file_1
                )

                profile_buffer_2 = generate_profile_card(username, new_xp, next_xp, new_rank, avatar_url)
                file_2 = discord.File(fp=profile_buffer_2, filename="profile_card.png")
         
                # DM to user
                await message.author.send(
                    f"🔥 Congrats {username}, you've ranked up to **{new_rank}**!",
                    file=file_2
                )

                # Also send to the channel (optional)
                await message.channel.send(
                    f"🏅 {message.author.mention} ranked up to **{new_rank}**! Show them some love 🎉"
                )

                # 🎯 Special congratulatory message for Master 3
                if new_rank == "Master 3":
                    dramatic_message = (
                        f"🎉 **TREMENDOUS ACHIEVEMENT!** 🎉\n\n"
                        f"{message.author.mention} **HAS REACHED THE PEAK OF MASTERY!**\n\n"
                        f"🏆 **MASTER 3** - The final frontier before the ultimate rank!\n"
                        f"⚡ Only **Apex Predator** stands above you now!\n\n"
                        f"🔥 **You are now among the ELITE!**\n"
                        f"💎 Your dedication, skill, and perseverance have brought you here!\n\n"
                        f"👑 **Bow down to the MASTER!** 👑"
                    )

                    # Send the dramatic message to the general channel
                    await general_channel.send(dramatic_message)

                    # Send a special DM to the user
                    special_dm = (
                        f"🌟 **INCREDIBLE ACCOMPLISHMENT!** 🌟\n\n"
                        f"**{username}**, you have conquered the ranks and reached **MASTER 3**!\n\n"
                        f"⚡ You stand at the threshold of greatness - only **Apex Predator** remains!\n"
                        f"💎 Your journey has been legendary, and this is your crowning achievement!\n\n"
                        f"🏆 **Welcome to the HALL OF MASTERS!**\n"
                        f"🎊 Keep pushing forward - the ultimate rank awaits! 🎊"
                    )

                    try:
                        await message.author.send(special_dm)
                    except Exception as e:
                        print(f"⚠️ Couldn't send special Master 3 DM to {message.author.name}: {e}")

                # 🔥⚡ ULTIMATE APEX PREDATOR ACHIEVEMENT ⚡🔥
                if new_rank == "Apex Predator":
                    apex_channel_message = (
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"⚡ **THE IMPOSSIBLE HAS BEEN ACHIEVED** ⚡\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                        f"🌟 **BEHOLD!** 🌟\n\n"
                        f"# {message.author.mention} HAS ASCENDED TO **APEX PREDATOR**!\n\n"
                        f"💀 **THE HIGHEST RANK IN EXISTENCE!** 💀\n"
                        f"👑 **THE PINNACLE OF POWER!** 👑\n"
                        f"⚔️ **THE ULTIMATE WARRIOR!** ⚔️\n\n"
                        f"🔥 **NO ONE STANDS ABOVE THIS LEGEND!** 🔥\n"
                        f"💎 Through blood, sweat, and countless battles, they have conquered ALL!\n"
                        f"🏆 This is not just a rank - this is **IMMORTALITY**!\n\n"
                        f"⚡ **ALL HAIL THE APEX PREDATOR!** ⚡\n"
                        f"🌌 **A GOD AMONG MORTALS!** 🌌\n\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"🎊 **LEGENDARY STATUS: UNLOCKED** 🎊\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                    )

                    # Send the ULTIMATE dramatic message to the general channel
                    await general_channel.send(apex_channel_message)

                    # Send an EPIC personal DM
                    apex_dm = (
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"⚡ **YOU HAVE DONE THE IMPOSSIBLE** ⚡\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                        f"🌟 **{username}** 🌟\n\n"
                        f"# YOU ARE NOW AN **APEX PREDATOR**!\n\n"
                        f"💀 **THE ABSOLUTE PEAK!**\n"
                        f"👑 **THE ULTIMATE CHAMPION!**\n"
                        f"⚔️ **THE SUPREME LEGEND!**\n\n"
                        f"🔥 You have reached the rank that few dare to dream of!\n"
                        f"💎 Your name will be etched in history forever!\n"
                        f"🏆 You stand alone at the summit - **UNMATCHED, UNRIVALED, UNSTOPPABLE!**\n\n"
                        f"⚡ **THIS IS YOUR LEGACY!** ⚡\n"
                        f"🌌 **THIS IS YOUR DESTINY!** 🌌\n\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"🎊 **WELCOME TO IMMORTALITY** 🎊\n"
                        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                    )

                    try:
                        await message.author.send(apex_dm)
                    except Exception as e:
                        print(f"⚠️ Couldn't send APEX PREDATOR DM to {message.author.name}: {e}")
                
                print(f"📬 Rank up DM + channel message sent to {username}")
            except Exception as e:
                print(f"⚠️ Couldn't send level-up DM to {message.author.name}: {e}")

    else:
        print(f"⏳ {message.author.name} is on XP cooldown")

    if bot.user in message.mentions and message.content.strip() == f"<@{bot.user.id}>":
        await message.channel.send("Hey what's up 😎")
        return
     
    await bot.process_commands(message)


# Give XP when user join any channel and stays there, and also rejoin after some time
'''
1. Give XP when user joins +2xp(not afk) , tracks the join time
2. track session milestones: 30mins -> 10xp , 90min -> 10xp
3. clean up memory: clears last_left_voice entries olderthan 3hr
''' 
last_left_voice = {} # { user_id: datetime of last leave }
voice_session_start = {} # { user_id: datetime of current join }
voice_milestones = {} # { user_id: set of XP milestone strings }

@bot.event
async def on_voice_state_update(member, before, after):
    global last_left_voice
    if member.bot:
        return

    user_id = member.id
    now = datetime.now(timezone.utc) # e.g., 2025-04-07 15:00:00
    afk_channel = member.guild.afk_channel

    # 🧹 Clean old leave records (older than 3 hours)
    cutoff = now - timedelta(hours=3) # substract 3hrs 
    for uid in list(last_left_voice):  # Use list to avoid RuntimeError while deleting
        if last_left_voice[uid] < cutoff:
            del last_left_voice[uid]

    # 🟢 User joins a VC (and it's not AFK)
    if before.channel is None and after.channel is not None and after.channel != afk_channel:
        should_award_xp = False
        if user_id not in last_left_voice:
            should_award_xp = True
        else:
            time_since_left = (now - last_left_voice[user_id]).total_seconds() / 60 # in minutes
            if time_since_left >= VOICE_REJOIN_COOLDOWN_MINUTES:
                should_award_xp = True
        if should_award_xp:
            # Award +2 XP for joining
            old_data = get_user_xp(user_id)
            old_xp = old_data[0] if old_data else 0
            old_rank = old_data[1] if old_data else "Bronze 1"

            new_xp = old_xp + XP_VOICE_JOIN
            new_rank = get_rank_from_xp(new_xp)
            update_user_xp(user_id, new_xp, new_rank)
            print(f"🎧 {member.name} joined VC and earned +{XP_VOICE_JOIN} XP → {new_xp}, Rank: {new_rank}")
            if new_rank!=old_rank:
                try:
                    await member.send(f"🔥 Congrats {member.name}, you've ranked up to **{new_rank}**!")

                    # Special message for Master 3 rank-up in voice channels
                    if new_rank == "Master 3":
                        special_dm = (
                            f"🌟 **INCREDIBLE ACCOMPLISHMENT!** 🌟\n\n"
                            f"**{member.name}**, you have conquered the ranks and reached **MASTER 3**!\n\n"
                            f"⚡ You stand at the threshold of greatness - only **Apex Predator** remains!\n"
                            f"💎 Your journey has been legendary, and this is your crowning achievement!\n\n"
                            f"🏆 **Welcome to the HALL OF MASTERS!**\n"
                            f"🎊 Keep pushing forward - the ultimate rank awaits! 🎊"
                        )
                        try:
                            await member.send(special_dm)
                        except Exception as e:
                            print(f"⚠️ Couldn't send special Master 3 DM to {member.name}: {e}")

                        # Also announce in general channel for voice rank-ups
                        general_channel = discord.utils.get(member.guild.text_channels, name=GENERAL_CHANNEL) \
                                          or member.guild.text_channels[0]
                        dramatic_message = (
                            f"🎉 **TREMENDOUS ACHIEVEMENT!** 🎉\n\n"
                            f"{member.mention} **HAS REACHED THE PEAK OF MASTERY IN VOICE CHANNELS!**\n\n"
                            f"🏆 **MASTER 3** - The final frontier before the ultimate rank!\n"
                            f"⚡ Only **Apex Predator** stands above you now!\n\n"
                            f"🔥 **You are now among the ELITE!**\n"
                            f"💎 Your dedication in voice channels has brought you here!\n\n"
                            f"👑 **Bow down to the MASTER!** 👑"
                        )
                        try:
                            await general_channel.send(dramatic_message)
                        except Exception as e:
                            print(f"⚠️ Couldn't send special Master 3 channel message for {member.name}: {e}")

                    # 🔥⚡ ULTIMATE APEX PREDATOR ACHIEVEMENT IN VOICE ⚡🔥
                    if new_rank == "Apex Predator":
                        apex_channel_message = (
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"⚡ **THE IMPOSSIBLE HAS BEEN ACHIEVED** ⚡\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                            f"🌟 **BEHOLD!** 🌟\n\n"
                            f"# {member.mention} HAS ASCENDED TO **APEX PREDATOR**!\n\n"
                            f"💀 **THE HIGHEST RANK IN EXISTENCE!** 💀\n"
                            f"👑 **THE PINNACLE OF POWER!** 👑\n"
                            f"⚔️ **THE ULTIMATE WARRIOR!** ⚔️\n\n"
                            f"🔥 **NO ONE STANDS ABOVE THIS LEGEND!** 🔥\n"
                            f"💎 Through blood, sweat, and countless battles, they have conquered ALL!\n"
                            f"🏆 This is not just a rank - this is **IMMORTALITY**!\n\n"
                            f"⚡ **ALL HAIL THE APEX PREDATOR!** ⚡\n"
                            f"🌌 **A GOD AMONG MORTALS!** 🌌\n\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"🎊 **LEGENDARY STATUS: UNLOCKED** 🎊\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                        )
                        
                        apex_dm = (
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"⚡ **YOU HAVE DONE THE IMPOSSIBLE** ⚡\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                            f"🌟 **{member.name}** 🌟\n\n"
                            f"# YOU ARE NOW AN **APEX PREDATOR**!\n\n"
                            f"💀 **THE ABSOLUTE PEAK!**\n"
                            f"👑 **THE ULTIMATE CHAMPION!**\n"
                            f"⚔️ **THE SUPREME LEGEND!**\n\n"
                            f"🔥 You have reached the rank that few dare to dream of!\n"
                            f"💎 Your name will be etched in history forever!\n"
                            f"🏆 You stand alone at the summit - **UNMATCHED, UNRIVALED, UNSTOPPABLE!**\n\n"
                            f"⚡ **THIS IS YOUR LEGACY!** ⚡\n"
                            f"🌌 **THIS IS YOUR DESTINY!** 🌌\n\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                            f"🎊 **WELCOME TO IMMORTALITY** 🎊\n"
                            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                        )
                        
                        try:
                            await member.send(apex_dm)
                        except Exception as e:
                            print(f"⚠️ Couldn't send APEX PREDATOR DM to {member.name}: {e}")
                        
                        try:
                            await general_channel.send(apex_channel_message)
                        except Exception as e:
                            print(f"⚠️ Couldn't send APEX PREDATOR channel message for {member.name}: {e}")

                except Exception as e:
                    print(f"⚠️ DM error to {member.name}: {e}")

            # Start tracking session
            voice_session_start[user_id] = now # used to store how long user in a VC
            voice_milestones[user_id] = set() # empty set that holds unique elements (no duplicates)
    
    # User leaves VC
    elif before.channel is not None and after.channel is None:
        last_left_voice[user_id] = now # get the time when user leaves
        print(f"📤 {member.name} left VC at {now.strftime('%H:%M:%S')}")
        voice_session_start.pop(user_id, None)
        voice_milestones.pop(user_id, None)

    # Still in VC - check milestones , 
    # discord will still fire this event periodically or voice changes or mutes or unmutes
    elif before.channel == afk_channel and after.channel != afk_channel:
        if user_id in voice_session_start:
            session_start = voice_session_start[user_id]
            duration_minute = (now - session_start).total_seconds() / 60

            # Init milestone set if missing
            if user_id not in voice_milestones:
                voice_milestones[user_id]= set()
            
            # 30min mark
            if duration_minute >=30 and "30min" not in voice_milestones[user_id]:
                voice_milestones[user_id].add("30min") # add an item
                await award_voice_xp(member, VOICE_MILESTONE_30MIN_XP)

            # 90-min mark
            if duration_minute >=90 and "90min" not in voice_milestones[user_id]:
                voice_milestones[user_id].add("90min")
                await award_voice_xp(member, VOICE_MILESTONE_90MIN_XP)

            # 180-min mark
            if duration_minute >=180 and "180min" not in voice_milestones[user_id]:
                voice_milestones[user_id].add("180min")
                await award_voice_xp(member, VOICE_MILESTONE_180MIN_XP)

            # 360-min mark
            if duration_minute >=360 and "360min" not in voice_milestones[user_id]:
                voice_milestones[user_id].add("360min")
                await award_voice_xp(member, VOICE_MILESTONE_360MIN_XP)

async def award_voice_xp(member, xp_amount):
    user_id = member.id
    old_data = get_user_xp(user_id)
    old_xp = old_data[0] if old_data else 0
    old_rank = old_data[1] if old_data else "Bronze 1"

    new_xp = old_xp + xp_amount
    new_rank = get_rank_from_xp(new_xp)
    update_user_xp(user_id, new_xp, new_rank)

    print(f"⏳ {member.name} earned +{xp_amount} XP for VC duration → {new_xp}, Rank: {new_rank}")

    if new_rank != old_rank:
        try:
            await member.send(f"🔥 Congrats {member.name}, you've ranked up to **{new_rank}**!")

            # Special message for Master 3 rank-up from voice milestones
            if new_rank == "Master 3":
                special_dm = (
                    f"🌟 **INCREDIBLE ACCOMPLISHMENT!** 🌟\n\n"
                    f"**{member.name}**, you have conquered the ranks and reached **MASTER 3**!\n\n"
                    f"⚡ You stand at the threshold of greatness - only **Apex Predator** remains!\n"
                    f"💎 Your dedication in voice channels has brought you here!\n\n"
                    f"🏆 **Welcome to the HALL OF MASTERS!**\n"
                    f"🎊 Keep pushing forward - the ultimate rank awaits! 🎊"
                )
                try:
                    await member.send(special_dm)
                except Exception as e:
                    print(f"⚠️ Couldn't send special Master 3 DM to {member.name}: {e}")

                # Also announce in general channel for milestone rank-ups
                general_channel = discord.utils.get(member.guild.text_channels, name=GENERAL_CHANNEL) \
                                  or member.guild.text_channels[0]
                dramatic_message = (
                    f"🎉 **TREMENDOUS ACHIEVEMENT!** 🎉\n\n"
                    f"{member.mention} **HAS REACHED THE PEAK OF MASTERY THROUGH VOICE DEDICATION!**\n\n"
                    f"🏆 **MASTER 3** - The final frontier before the ultimate rank!\n"
                    f"⚡ Only **Apex Predator** stands above you now!\n\n"
                    f"🔥 **You are now among the ELITE!**\n"
                    f"💎 Your commitment to voice channels has paid off!\n\n"
                    f"👑 **Bow down to the MASTER!** 👑"
                )
                try:
                    await general_channel.send(dramatic_message)
                except Exception as e:
                    print(f"⚠️ Couldn't send special Master 3 channel message for {member.name}: {e}")

            # 🔥⚡ ULTIMATE APEX PREDATOR ACHIEVEMENT FROM VOICE MILESTONES ⚡🔥
            if new_rank == "Apex Predator":
                apex_channel_message = (
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"⚡ **THE IMPOSSIBLE HAS BEEN ACHIEVED** ⚡\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"🌟 **BEHOLD!** 🌟\n\n"
                    f"# {member.mention} HAS ASCENDED TO **APEX PREDATOR**!\n\n"
                    f"💀 **THE HIGHEST RANK IN EXISTENCE!** 💀\n"
                    f"👑 **THE PINNACLE OF POWER!** 👑\n"
                    f"⚔️ **THE ULTIMATE WARRIOR!** ⚔️\n\n"
                    f"🔥 **NO ONE STANDS ABOVE THIS LEGEND!** 🔥\n"
                    f"💎 Through blood, sweat, and countless battles, they have conquered ALL!\n"
                    f"🏆 This is not just a rank - this is **IMMORTALITY**!\n\n"
                    f"⚡ **ALL HAIL THE APEX PREDATOR!** ⚡\n"
                    f"🌌 **A GOD AMONG MORTALS!** 🌌\n\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"🎊 **LEGENDARY STATUS: UNLOCKED** 🎊\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                )
                
                apex_dm = (
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"⚡ **YOU HAVE DONE THE IMPOSSIBLE** ⚡\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"🌟 **{member.name}** 🌟\n\n"
                    f"# YOU ARE NOW AN **APEX PREDATOR**!\n\n"
                    f"💀 **THE ABSOLUTE PEAK!**\n"
                    f"👑 **THE ULTIMATE CHAMPION!**\n"
                    f"⚔️ **THE SUPREME LEGEND!**\n\n"
                    f"🔥 You have reached the rank that few dare to dream of!\n"
                    f"💎 Your name will be etched in history forever!\n"
                    f"🏆 You stand alone at the summit - **UNMATCHED, UNRIVALED, UNSTOPPABLE!**\n\n"
                    f"⚡ **THIS IS YOUR LEGACY!** ⚡\n"
                    f"🌌 **THIS IS YOUR DESTINY!** 🌌\n\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"🎊 **WELCOME TO IMMORTALITY** 🎊\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                )
                
                try:
                    await member.send(apex_dm)
                except Exception as e:
                    print(f"⚠️ Couldn't send APEX PREDATOR DM to {member.name}: {e}")
                
                general_channel = discord.utils.get(member.guild.text_channels, name=GENERAL_CHANNEL) \
                                  or member.guild.text_channels[0]
                try:
                    await general_channel.send(apex_channel_message)
                except Exception as e:
                    print(f"⚠️ Couldn't send APEX PREDATOR channel message for {member.name}: {e}")

        except Exception as e:
            print(f"⚠️ Couldn't DM {member.name}: {e}")


@bot.command() # ctx -> context of the command, like message, author, channel
async def comp(ctx, member: discord.Member = None): # let user @mention someone and get info
    """
    Usage : !comp or !comp @user
    """
    target = member or ctx.author # ctx.author : the user who used the command
    user_data = get_user_xp(target.id)

    if user_data:
        xp, level = user_data
        await ctx.send(f"🏅 **{target.display_name}** is ranked **{level}**.")
    else:
        await ctx.send(f"ℹ️ {target.display_name} hasn't earned any XP yet.")


@bot.command()
async def rank(ctx):
    #from database import cursor
    from src.database.database_postgres import cursor
    cursor.execute("SELECT user_id , xp , level FROM xp_system ORDER BY xp DESC LIMIT 10")
    top_users = cursor.fetchall() # reads all the rows returned by the query into a list of tuples.
    if not top_users:
        await ctx.send("📉 No XP data found yet.")
        return
    

    embed = discord.Embed(
        title="🏆 XP Leaderboard – Top 10",
        color=discord.Color.gold()
    )
    medals = ["🥇", "🥈", "🥉", "🎖️", "🎖️", "🏅", "🏅", "🏅", "🏅", "🏅"]

    for i, (user_id, xp, level) in enumerate(top_users):
        try:
            user = ctx.guild.get_member(int(user_id)) or await ctx.guild.fetch_member(int(user_id))
            username = user.display_name
        except discord.NotFound:
            username = f"User ID: {user_id} (left server)"
        except Exception as e:
            username = f"Unknown User ({user_id})"
            print(f"⚠️ Failed to fetch user {user_id}: {e}")
        
        medal = medals[i] if i < len(medals) else "🔥"
        embed.add_field(
            name=f"{medals[i]} {username}",
            value=f"XP: **{xp}** | Rank: **{level}**",
            inline=False
        )
    
    await ctx.send(embed=embed)

@bot.command()
async def profile(ctx):
    user = ctx.author
    user_data = get_user_xp(user.id)
    if not user_data:
        await ctx.send("ℹ️ You haven't earned any XP yet!")
        return
    
    xp , level = user_data
    username = user.display_name
    avatar_url = avatar_url = user.display_avatar.url  # Best way to get avatar
    # next_xp = ((xp//500)+1)*500 # next rank
    next_xp = get_next_xp_threshold(xp)  # Get next XP threshold for level up

    # emoji_name = rank_to_emoji.get(level)
    badge_image_url = None

    # if emoji_name:
    #     for emoji in ctx.guild.emojis: # goes through all emoji objects
    #         if emoji.name == emoji_name:
    #             badge_image_url = emoji.url # return the url of the emoji
    #             break

    filename = f"profile_{username.replace(' ', '_')}.png"
    profile_buffer = generate_profile_card(username, xp, next_xp, level, avatar_url=avatar_url)
    file = discord.File(fp=profile_buffer, filename=filename ) # convert in to discord compatible file object
    await ctx.send(file= file)

# Command for gaming assistant
@bot.command()
async def ask(ctx, *, query):
    """
    Search command using Perplexity API with safety filtering.
    Simplified from the old Tavily + Gemini pipeline.
    Supports replying to messages to include context.
    """
    status_msg = await ctx.send("🧠 Son of Ainkill is thinking hard... sharpening his blades of knowledge! ⚔️ ഒന്ന് കാത്തിരിയ്ക്കൂ 🕵️")
    
    try:
        # Check if this is a reply to another message
        full_query = query
        has_image = False
        image_url = None
        
        if ctx.message.reference and ctx.message.reference.message_id:
            try:
                # Fetch the referenced message
                referenced_msg = await ctx.channel.fetch_message(ctx.message.reference.message_id)
                
                # Check for image attachments first
                if referenced_msg.attachments:
                    for attachment in referenced_msg.attachments:
                        # Check if it's an image
                        if attachment.content_type and attachment.content_type.startswith('image/'):
                            has_image = True
                            image_url = attachment.url
                            break
                
                # If there's an image, use vision API
                if has_image:
                    # Build context with referenced text if available
                    context = ""
                    if referenced_msg.content:
                        context = f"Context from referenced message: {referenced_msg.content}\n\n"
                    
                    full_query = f"{context}User question: {query}"
                    response = analyze_image_with_query(image_url, full_query, provider="openai")
                else:
                    # No image, handle as text-only
                    context_parts = []
                    
                    # Add text content if available
                    if referenced_msg.content:
                        context_parts.append(f"Referenced message: {referenced_msg.content}")
                    
                    # Combine the referenced message context with the user's query
                    if context_parts:
                        context_text = "\n".join(context_parts)
                        full_query = f"""
Context:
{context_text}

User is asking a follow-up question.
Answer clearly using the context above.

Question:
{query}
"""                 
                    response = ask_question(full_query)
                
            except discord.NotFound:
                # Referenced message was deleted or not found
                response = ask_question(query)
            except Exception as e:
                print(f"⚠️ Error fetching referenced message: {e}")
                # Continue with just the query if fetching fails
                response = ask_question(query)
        else:
            # No referenced message, just use the query
            response = ask_question(full_query)
        
        await status_msg.delete()
        await ctx.send(response)
    except Exception as e:
        print(f"❌ Error in !ask command: {e}")
        await status_msg.delete()
        await ctx.send("⚠️ Something went wrong. Please try again.")


# Command for image generatation
@bot.command()
@cooldown(1, 10, BucketType.user)  # 1 use per 10 seconds per user
async def generate(ctx , *,idea):
    # Check if user is allowed to use this feature
    user_id = ctx.author.id
    user_data = get_user_xp(user_id)
    user_rank = user_data[1] if user_data else "Bronze 1"
    allowed , message = can_generate_image(user_id, user_rank)
    if not allowed:
        await ctx.send(message)
        return
    
    thinking_msg = await ctx.send("🎨 Generating your idea... ഒന്ന് കാത്തിരിക്ക് 😄")

    prompt = refine_prompt(idea) 
    print("🧠 The initial response from LLM is:", prompt)
    if not prompt or "inappropriate" in prompt.lower() or "❌" in prompt:
        await thinking_msg.edit(content=" 🚫 Yadaa.. നിന്നോടൊന്നും പറഞ്ഞത് ഒന്നും പോരേ ****, Be Polite next time")
        return # Exit early
    
    image_data = generate_image(prompt)
    if image_data:
        # ByteIO provides a file like interface to work with bytes ,
        # Discord.File() expects file-like object, which is why BytesIO is used as a bridge
        image_file = discord.File(BytesIO(image_data), filename="generated.png")
        await thinking_msg.delete()
        await ctx.send(f"🖼️ **Your idea**: `{idea}`", file=image_file)
    else:
        await thinking_msg.edit(content="⚠️ Couldn't generate the image. Try again.")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, CommandOnCooldown):
        await ctx.send(f"⏳ Iam sleeping right now! Try after few minutes.")
    else:
        # Re-raise other errors so they can be logged or handled by other error handlers
        raise error


@bot.command(name="help")
async def custom_help(ctx):
    help_text = """
**🛠️ Iam systrogenesis, but People call me "Son of Ainkill" 😎,💬 എന്താ മോനെ വേണ്ട :**

`!comp [@user]` – View the current rank of a user. If no user is mentioned, shows your own rank.

`!rank` – See the top 5 ranked members in the server.

`!profile` – View your profile card and XP progress.

`!ask <your question>` – Ask any gaming-related question (patch notes, meta updates, weapon changes). I’ll fetch the latest info from the internet and reply with a short answer + source. 🎮📰

`!generate <idea>` – Generate an **image** as in your imagination.

`!help` – Show this help message.

🗨️ XP is gained by chatting, posting media, replying, sharing links, and joining voice channels and staying in VCs.
    """
    await ctx.send(help_text)


# Keep the bot alive and run it
keep_alive() #Kicks off the Flask server in a background thread
bot.run(BOT_TOKEN)
