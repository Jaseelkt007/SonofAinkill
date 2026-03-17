# early_exit.py
from typing import Dict, Any, List

KEYWORDS_DIRECT = ["patch notes","changelog","what's new","release notes","specifications","tech specs","official"]

def looks_authoritative(url: str, title: str = "") -> bool:
    url_l = (url or "").lower()
    title_l = (title or "").lower()
    if any(k in url_l for k in ["docs","developer","support","help","release","patch","newsroom","press","official","specs"]):
        return True
    if any(k in title_l for k in KEYWORDS_DIRECT):
        return True
    return False

def try_early_exit(snippets: List[Dict[str, Any]], route_label: str, confidence_gate: float) -> Dict[str, Any] | None:
    """
    Return a single authoritative snippet if confident enough.
    Strategy:
      - Prefer official-looking domains for "official_patch" and "product" routes.
      - Require a decent score or strong title match.
    """
    if not snippets:
        return None
    # Sort by: official -> score -> shorter URL path length
    def url_depth(u: str) -> int: # Shorted URLs are often more authoritative than long nested ones
        return u.count("/") if u else 99

    ranked = sorted(snippets, key=lambda s: (
        looks_authoritative(s.get("url",""), s.get("title","")),
        s.get("score", 0.0),
        -url_depth(s.get("url","")) # negative sign for : lower depth = highter priority
    ), reverse=True)

    top = ranked[0]
    official = looks_authoritative(top.get("url",""), top.get("title",""))
    score = top.get("score", 0.0)

    # slightly different gates per route
    if route_label in ["official_patch","product"] and official and score >= confidence_gate:
        return top
    if route_label in ["news","bio","general"] and official and score >= (confidence_gate + 0.05):
        return top
    return None
