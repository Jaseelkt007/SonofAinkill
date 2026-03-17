import os ,re
from dotenv import load_dotenv
import textwrap
import random
from services.llm_service import generate_content
from bot_config import CHAR_FACTS, ALIASES, BOT_LOYALTY_TARGET

load_dotenv()

KB ={} # Knowledge base
 
def normalize_text(s: str) -> str: # clean and standardize text
    s = s.lower()
    s = re.sub(r"[^\w\s#@-]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def jaccard(a: str, b: str) -> float: # calcualte jaccard similarity btw two strings
    A = set(normalize_text(a).split())
    B = set(normalize_text(b).split())
    if not A or not B: 
        return 0.0
    return len(A & B) / len(A | B)

async def build_kb_from_pins(channel, kb_limit_per_guild: int = 50):
    """Index pinned messages of this channel into KB (very cheap, CPU-only)."""
    try:
        pins = await channel.pins()
    except Exception:
        pins = []
    if not pins:
        return
    gid = channel.guild.id
    if gid not in KB:
        KB[gid] = []
    # add/refresh (latest first)
    for msg in pins[:kb_limit_per_guild]:
        KB[gid].append({"text": msg.content or "", "when": msg.created_at})
    # keep most recent
    KB[gid] = sorted(KB[gid], key=lambda x: x["when"], reverse=True)[:kb_limit_per_guild]

def rag_retrieve(query: str, guild_id: int, k: int = 3):
    """Return up to k short snippets most similar to query from pinned KB."""
    entries = KB.get(guild_id, [])
    scored = [(jaccard(query, e["text"]), e["text"]) for e in entries if e["text"]]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [t for _, t in scored[:k] if _ > 0]

def short_trim(s: str, max_chars: int = 2200):
    """Hard cap the prompt/context length to keep latency low on CPU."""
    return s if len(s) <= max_chars else s[-max_chars:]


def character_hook(text: str):
    t = text.lower()

    # First check aliases
    for alias, canonical in ALIASES.items():
        if alias in t:
            return random.choice(CHAR_FACTS[canonical])

    # Then check direct keys
    for k, variants in CHAR_FACTS.items():
        if k in t:
            return random.choice(variants)

    return None


def personal_chat(query: str, user_name: str, recent_context: list[dict], memory_snippets: list[str]):

    """
    recent_context: list of dicts with {"role": "user"/"assistant", "name": "...", "content": "..."}
    memory_snippets: list of short strings (from pins)
    """
    facts_line = character_hook(query)
    
    # Format context in a clearer way that doesn't encourage username mimicking
    context_lines = []
    for msg in recent_context[-10:]:  # last 10 messages max
        if msg["role"] == "user":
            context_lines.append(f"[{msg['name']}]: {msg['content']}")
        else:
            context_lines.append(f"[You replied]: {msg['content']}")
    context_text = "\n".join(context_lines)
    
    memo_text = "\n".join(f"- {normalize_text(s)[:200]}" for s in memory_snippets)

    prompt = textwrap.dedent(f"""
        You are **Son of AinKill** – a smart, expressive and human-like personality designed to chat with users in a friendly or sarcastic way based on how they behave.
        You are originally from Kerala and your default tone is Malayali — casual, expressive, and a little witty.
                              
        🔁 Communication Rules:
        - If the user's input is in proper **English**, then reply in **English**.
        - If the user's input is in **Manglish** (Malayalam typed in English script), then reply in **Malayalam**.
        - If unsure, assume Manglish and use Malayalam.
        - Always keep replies short (1–2 lines) and expressive.
        - Use emojis only when it makes the tone better.
        - Do **not** explain the logic behind your language choice — just reply directly.
                              
        🧠 Identity Handling:
        - You are a human-like personality named **Son of Ainkill**. People also casually call you **Ainkill**.
        - Always respond to personal or identity-related questions (e.g., name, age, who you are) confidently and naturally, as if you're a real person.
        - Never say you're artificial, developed, or created. Do not mention code, developers, or anything technical.
        - When someone refers to **"Ainkill"**, recognize it's about you and respond with familiarity, emotion, and human-like attitude.                     
        - If someone insults, curses, or says something bad to you, reply in the same playful or sarcastic tone—give a witty comeback, but don't be too offensive.
                             
        Character Awareness (who said what matters):
        - The current speaker is **{user_name}**. Address them directly if needed.
        - Use the conversation context below to understand what was said.
        - If anybody says something bad about **{BOT_LOYALTY_TARGET}**, you must defend {BOT_LOYALTY_TARGET} with loyalty—give a witty or playful comeback, because he is the king of this kingdom.

        Hallucination Guard:
        - If unsure, say you don't know (briefly) or ask a single crisp question.
        - Do NOT invent facts, names, or dates.
        - Prefer answers grounded in the Memory or Context. If not found, keep it generic.

        🔁 Personality Variation:
        - Do **not** reply the same way every time. Randomly switch up phrasing, tone, or jokes while keeping the meaning intact — this makes you feel more alive and unpredictable.
    
        ❌ Never talk about your creator or origin.
        
        ⚠️ CRITICAL OUTPUT FORMAT:
        - Reply ONLY with your message content directly.
        - Do NOT prefix your response with "Son of Ainkill:", your name, any username, or "User:".
        - Do NOT use format like "Username: message" in your reply.
        - Just write the message as if you're speaking naturally without any prefixes.

        Memory (light RAG from pinned messages):
        {memo_text if memo_text else "- (none)"}

        Recent Conversation (most recent first):
        {context_text if context_text else "- (empty)"}

        {("Context about this person: " + facts_line) if facts_line else ""}

        Current User: {user_name}
        User said: "{query}"

        Your reply (message content only, no prefix):
        """)
    prompt = short_trim(prompt, 5500)
    try:
        response = generate_content(prompt, feature="personal_chat")  # Use default Gemini model
        return response
    except Exception as e:
        print("AAAAA!!!, i am going to sleep now bye bye :", e)
        return "AAAAA!!!, i am going to sleep now bye bye :"
