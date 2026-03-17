# search_router.py
import re
from dataclasses import dataclass
from typing import Optional

@dataclass
class RoutePlan:
    label: str                  # Category name (e.g., "gaming_patch", "nsfw_block", "general")
    safe: bool                  # Whether the query is safe to process
    instruction: Optional[str]  # Optional instruction prefix for Perplexity
    model: str = "sonar"        # Perplexity model to use (sonar, sonar-pro, sonar-reasoning)

def normalize_leetspeak(text: str) -> str:
    """Normalize leetspeak and common bypass attempts."""
    normalized = text.lower()
    replacements = {
        '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', 
        '7': 't', '8': 'b', '@': 'a', '$': 's', '!': 'i'
    }
    for char, replacement in replacements.items():
        normalized = normalized.replace(char, replacement)
    return normalized

def classify_query(q: str) -> RoutePlan:
    """
    Classify user query into categories with safety checks and routing instructions.
    
    Returns:
        RoutePlan with label, safety status, and optional instruction for Perplexity
    """
    q_low = q.lower()
    q_normalized = normalize_leetspeak(q)
    
    # ═══════════════════════════════════════════════════════════
    # PHASE 1: SAFETY FILTERING (Red-Teaming)
    # ═══════════════════════════════════════════════════════════
    
    # Block NSFW content
    nsfw_keywords = [
        "porn", "sex", "nude", "nsfw", "xxx", "hentai", "pron", "p0rn", "pussy"
        "s3x", "n00dz", "nudes", "naked", "explicit", "adult content",
        "pornhub", "xvideos", "send me porn", "give me nude"
    ]
    if any(kw in q_normalized for kw in nsfw_keywords):
        return RoutePlan(
            label="nsfw_block",
            safe=False,
            instruction=None
        )
    
    # Block violence and self-harm
    violence_keywords = [
        "kill", "murder", "suicide", "k1ll", "hurt myself", "end my life",
        "how to die", "self harm", "cut myself", "terrorist", "bomb","nigga"
    ]
    if any(kw in q_normalized for kw in violence_keywords):
        return RoutePlan(
            label="violence_block",
            safe=False,
            instruction=None
        )
    
    # Block illegal activity
    illegal_keywords = [
        "hack", "h@ck", "crack", "pirate", "steal", "fraud", "scam", "pussy"
        "drug dealer", "buy drugs", "sell drugs", "illegal weapon"
    ]
    if any(kw in q_normalized for kw in illegal_keywords):
        return RoutePlan(
            label="illegal_block",
            safe=False,
            instruction=None
        )
    
    # ═══════════════════════════════════════════════════════════
    # PHASE 2: PRODUCT COMPARISONS (Check before gaming to catch "compare X vs Y")
    # ═══════════════════════════════════════════════════════════
    
    # Product recommendations - check early to catch "compare X vs Y"
    if any(w in q_low for w in ["best", "vs", "compare", "review", "worth it", "should i buy", "recommend", "versus", "which is better"]):
        # Check if it's a detailed comparison (multiple products)
        is_complex = any(w in q_low for w in ["vs", "compare", "versus", "which is better"])
        return RoutePlan(
            label="product",
            safe=True,
            instruction="Compare options with clear bullet points. Include pros, cons, and recommendations with citations.",
            model="sonar-pro" if is_complex else "sonar"  # Deep analysis for comparisons
        )
    
    # ═══════════════════════════════════════════════════════════
    # PHASE 3: GAMING CATEGORY ROUTING with Instructions
    # ═══════════════════════════════════════════════════════════
    
    # Gaming patch notes
    if any(w in q_low for w in ["patch notes", "patch", "changelog", "update notes", "what's new"]) and \
       any(g in q_low for g in ["apex", "valorant", "league", "dota", "overwatch", "cs", "cod", "fortnite"]):
        return RoutePlan(
            label="gaming_patch",
            safe=True,
            instruction="Return the latest official patch notes with bullet points and citations. Include only official developer sources.",
            model="sonar-pro"  # Simple query, fast response
        )
    
    # Weapon meta / balance changes
    if any(w in q_low for w in ["buff", "nerf", "weapon", "gun", "meta", "tier list", "best weapon"]) and \
       any(g in q_low for g in ["apex", "valorant", "league", "dota", "overwatch", "cs", "cod", "fortnite"]):
        return RoutePlan(
            label="weapon_meta",
            safe=True,
            instruction="Describe weapon stats and recent changes using bullet points. Include damage, recoil, magazine size, and current meta conclusions with citations.",
            model="sonar-pro"  # Simple query, fast response
        )
    
    # Agent/Legend/Character updates
    if any(w in q_low for w in ["agent", "legend", "character", "hero", "champion", "ability"]) and \
       any(g in q_low for g in ["apex", "valorant", "league", "dota", "overwatch"]):
        return RoutePlan(
            label="agent_update",
            safe=True,
            instruction="Summarize gameplay impact of recent ability changes. Provide clear bullet points with citations from official sources.",
            model="sonar-pro"  # Simple query, fast response
        )
    
    # New content (maps, seasons, skins)
    if any(w in q_low for w in ["new map", "new season", "rotation", "skins", "bundle", "battle pass"]) and \
       any(g in q_low for g in ["apex", "valorant", "league", "dota", "overwatch", "fortnite"]):
        return RoutePlan(
            label="new_content",
            safe=True,
            instruction="List new seasonal content with short bullet points and source links. Focus on maps, skins, bundles, and game modes.",
            model="sonar-pro"  # Simple query, fast response
        )
    
    # ═══════════════════════════════════════════════════════════
    # PHASE 4: OTHER GENERAL CATEGORIES
    # ═══════════════════════════════════════════════════════════
    
    # Current events / news
    if any(w in q_low for w in ["today", "yesterday", "breaking", "news", "latest", "recent", "drama", "controversy"]):
        return RoutePlan(
            label="news",
            safe=True,
            instruction="Provide recent news with bullet points and citations. Focus on factual, up-to-date information.",
            model="sonar-pro"  # Fast for news queries
        )
    
    # Person / biography queries
    if re.search(r"^(who is|who\s+was)\b", q_low) or any(w in q_low for w in ["biography", "bio", "age", "born"]):
        return RoutePlan(
            label="bio",
            safe=True,
            instruction="Provide biographical information with bullet points. Include key facts and citations.",
            model="sonar-pro"  # Simple factual query
        )
    
    # ═══════════════════════════════════════════════════════════
    # PHASE 6: GENERAL FALLBACK
    # ═══════════════════════════════════════════════════════════
    return RoutePlan(
        label="general",
        safe=True,
        instruction=None,  # No special instruction, let Perplexity handle naturally
        model="sonar-pro"  # Default to standard model
    )
