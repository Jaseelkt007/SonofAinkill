# This file is to avoid remove duplicate search results
from typing import List, Dict, Any
import re

def clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip().lower() # replace one or more whitespace with a single space
    # strip boilerplate-ish fragments that repeat across mirrors
    text = re.sub(r"(sign in|cookie.*accept|subscribe|follow us).*", "", text) # remove common boilerplate fragments like signin, subscribe etc.
    return text

def shingles3(s: str):
    toks = s.split() # split by whitespace
    return set(" ".join(toks[i:i+3]) for i in range(len(toks)-2)) if len(toks) >= 3 else {s} # return of set of 3-word shingles

def jaccard(a: set, b: set) -> float:
    if not a or not b: return 0.0
    return len(a & b) / len(a | b) # Jaccard similarity btw two sets: intersection / union , for text similarity, identify near-duplicates

def dedupe_snippets(snippets: List[Dict[str, Any]], overlap_threshold: float = 0.6) -> List[Dict[str, Any]]:
    """
    snippets: [{ 'title':..., 'url':..., 'content':..., 'score':... }]
    Keep one representative when two snippets are near-duplicates (by 3-gram Jaccard).
    Prefer higher score and more 'official' looking domains.
    """
    def is_official(url: str) -> bool: # check if the URL is from an official source
        return any(k in url for k in ["ea.com","respawn.com","playapex.com","playvalorant.com","riotgames.com",
                                      "store.steampowered.com","support.google.com","developer","docs"])

    processed = []
    chosen = []

    for s in snippets:
        txt = clean((s.get("content") or s.get("snippet") or s.get("title") or "")[:2000])
        s["_clean"] = txt
        s["_sh3"] = shingles3(txt)
        s["_official"] = is_official(s.get("url",""))
        processed.append(s)

    for s in sorted(processed, key=lambda x: (x["_official"], x.get("score", 0.0)), reverse=True): # sorts based on 2 criteria: official status and the score (scores are from tavily results).
        if not s["_clean"]:
            continue
        if any(jaccard(s["_sh3"], c["_sh3"]) >= overlap_threshold for c in chosen):
            continue
        chosen.append(s)

    # drop helper keys
    for s in chosen:
        for k in ["_clean","_sh3","_official"]:
            s.pop(k, None)
    return chosen