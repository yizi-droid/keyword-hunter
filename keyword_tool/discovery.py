"""
Keyword Discovery Engine
========================
Takes a seed keyword and returns:
  - Google autocomplete variants (alphabet + question prefix expansion)
  - People Also Ask (PAA) style question patterns
  - Related search suggestions
  - Intent classification (informational / commercial / transactional / navigational)

Usage:
    from keyword_tool.discovery import discover
    results = discover("AI tools for teachers")
"""

import requests
import time
import random
import re
from typing import List, Dict

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

AUTOCOMPLETE_URL = "https://suggestqueries.google.com/complete/search"
RELATED_URL = "https://suggestqueries.google.com/complete/search"

ALPHABET = list("abcdefghijklmnopqrstuvwxyz")
QUESTION_PREFIXES = [
    "how to", "how do", "what is", "what are", "why is", "why do",
    "when to", "where to", "which", "can i", "should i", "is there",
    "best way to", "how much", "how many",
]
BUYING_PREFIXES = [
    "best", "top", "review", "vs", "alternative", "compare",
    "buy", "price", "cheap", "affordable", "free", "discount",
    "recommended", "worth it",
]

INTENT_RULES = {
    "transactional": [
        r"\bbuy\b", r"\bprice\b", r"\bcheap\b", r"\bdiscount\b",
        r"\baffordable\b", r"\bfree trial\b", r"\bpurchase\b", r"\bsubscription\b",
    ],
    "commercial": [
        r"\bbest\b", r"\btop\b", r"\breview\b", r"\bvs\b", r"\balternative\b",
        r"\bcompare\b", r"\brecommended\b", r"\bworth it\b", r"\branking\b",
    ],
    "informational": [
        r"\bhow\b", r"\bwhat\b", r"\bwhy\b", r"\bwhen\b", r"\bwhere\b",
        r"\bwhich\b", r"\bguide\b", r"\btutorial\b", r"\btips\b", r"\bexplain\b",
        r"\bexample\b", r"\blearn\b", r"\bunderstand\b",
    ],
    "navigational": [
        r"\blogin\b", r"\bsign in\b", r"\bwebsite\b", r"\bofficial\b",
        r"\bdownload\b", r"\bapp\b", r"\bplatform\b",
    ],
}

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]


# ---------------------------------------------------------------------------
# Core fetch with rate-limit protection
# ---------------------------------------------------------------------------

def _fetch_suggestions(query: str, retries: int = 3) -> List[str]:
    """Fetch Google autocomplete suggestions for a query string."""
    params = {
        "client": "firefox",
        "q": query,
        "hl": "en",
        "gl": "us",
    }
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    for attempt in range(retries):
        try:
            resp = requests.get(
                AUTOCOMPLETE_URL, params=params, headers=headers, timeout=8
            )
            if resp.status_code == 200:
                data = resp.json()
                # Response format: [query, [suggestion1, suggestion2, ...]]
                if isinstance(data, list) and len(data) > 1:
                    return [s.lower().strip() for s in data[1] if isinstance(s, str)]
            elif resp.status_code == 429:
                wait = (2 ** attempt) + random.uniform(1, 2)
                time.sleep(wait)
        except Exception:
            time.sleep(random.uniform(1, 2))
    return []


def _polite_sleep():
    """Random delay between requests to avoid rate limiting."""
    time.sleep(random.uniform(1.2, 2.8))


# ---------------------------------------------------------------------------
# Intent classifier
# ---------------------------------------------------------------------------

def classify_intent(keyword: str) -> str:
    """Classify keyword intent using rule-based pattern matching."""
    kw = keyword.lower()
    # Check in priority order: transactional > commercial > navigational > informational
    for intent, patterns in INTENT_RULES.items():
        for pattern in patterns:
            if re.search(pattern, kw):
                return intent
    return "informational"  # default


# ---------------------------------------------------------------------------
# Discovery modules
# ---------------------------------------------------------------------------

def _alphabet_expansion(seed: str) -> List[str]:
    """Expand seed keyword with alphabet suffixes: 'seed a', 'seed b', ..."""
    results = []
    for letter in ALPHABET:
        query = f"{seed} {letter}"
        suggestions = _fetch_suggestions(query)
        results.extend(suggestions)
        _polite_sleep()
    return results


def _question_expansion(seed: str) -> List[str]:
    """Expand seed with question prefixes."""
    results = []
    for prefix in QUESTION_PREFIXES:
        query = f"{prefix} {seed}"
        suggestions = _fetch_suggestions(query)
        results.extend(suggestions)
        _polite_sleep()
    return results


def _buying_expansion(seed: str) -> List[str]:
    """Expand seed with buying-intent prefixes."""
    results = []
    for prefix in BUYING_PREFIXES:
        query = f"{prefix} {seed}"
        suggestions = _fetch_suggestions(query)
        results.extend(suggestions)
        _polite_sleep()
    return results


def _seed_direct(seed: str) -> List[str]:
    """Direct autocomplete for the seed itself."""
    return _fetch_suggestions(seed)


# ---------------------------------------------------------------------------
# PAA-style question generation (heuristic, no scraping needed)
# ---------------------------------------------------------------------------

def _generate_paa_patterns(seed: str) -> List[Dict]:
    """
    Generate People Also Ask style questions based on the seed keyword.
    These mirror common PAA patterns without requiring live scraping.
    Returns list of {keyword, intent} dicts.
    """
    templates = [
        f"what is the best {seed}",
        f"how to use {seed}",
        f"is {seed} free",
        f"what are the benefits of {seed}",
        f"how does {seed} work",
        f"what is {seed}",
        f"why use {seed}",
        f"can {seed} replace",
        f"how much does {seed} cost",
        f"what are examples of {seed}",
        f"{seed} for beginners",
        f"{seed} tips and tricks",
        f"best {seed} 2026",
        f"{seed} review",
        f"{seed} pros and cons",
        f"free {seed} tools",
        f"{seed} vs",
        f"how to get started with {seed}",
        f"{seed} for elementary school",
        f"{seed} for middle school",
        f"{seed} for high school",
        f"{seed} lesson plan",
        f"{seed} classroom activities",
    ]
    return [
        {"keyword": t, "source": "paa_pattern", "intent": classify_intent(t)}
        for t in templates
    ]


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def discover(
    seed: str,
    mode: str = "full",
    verbose: bool = True,
) -> List[Dict]:
    """
    Discover keyword variations for a seed keyword.

    Args:
        seed:    Seed keyword (e.g. "AI tools for teachers")
        mode:    "full" (all expansions) | "quick" (direct + questions only)
        verbose: Print progress to stdout

    Returns:
        List of dicts: {keyword, source, intent}
    """
    if verbose:
        print(f"\n[Discovery] Seed: '{seed}' | Mode: {mode}")
        print("-" * 50)

    all_keywords: List[str] = []

    # 1. Direct autocomplete
    if verbose:
        print("[1/4] Fetching direct autocomplete...")
    direct = _seed_direct(seed)
    all_keywords.extend([(kw, "direct") for kw in direct])
    if verbose:
        print(f"      → {len(direct)} suggestions")

    # 2. Question expansion
    if verbose:
        print("[2/4] Question prefix expansion...")
    questions = _question_expansion(seed)
    all_keywords.extend([(kw, "question") for kw in questions])
    if verbose:
        print(f"      → {len(questions)} suggestions")

    # 3. Buying intent expansion (full mode only)
    if mode == "full":
        if verbose:
            print("[3/4] Buying intent expansion...")
        buying = _buying_expansion(seed)
        all_keywords.extend([(kw, "buying") for kw in buying])
        if verbose:
            print(f"      → {len(buying)} suggestions")

        # 4. Alphabet expansion (full mode only — slow but thorough)
        if verbose:
            print("[4/4] Alphabet expansion (26 letters)...")
        alpha = _alphabet_expansion(seed)
        all_keywords.extend([(kw, "alphabet") for kw in alpha])
        if verbose:
            print(f"      → {len(alpha)} suggestions")
    else:
        if verbose:
            print("[3/4] Skipped (quick mode)")
            print("[4/4] Skipped (quick mode)")

    # Deduplicate (keep first occurrence, preserve source)
    seen = set()
    unique_results = []
    for kw, source in all_keywords:
        kw_clean = kw.strip().lower()
        if kw_clean and kw_clean not in seen:
            seen.add(kw_clean)
            unique_results.append({
                "keyword": kw_clean,
                "source": source,
                "intent": classify_intent(kw_clean),
            })

    # Add PAA patterns (heuristic)
    paa = _generate_paa_patterns(seed)
    for item in paa:
        if item["keyword"] not in seen:
            seen.add(item["keyword"])
            unique_results.append(item)

    if verbose:
        print(f"\n[Discovery] Total unique keywords: {len(unique_results)}")
        intent_counts = {}
        for r in unique_results:
            intent_counts[r["intent"]] = intent_counts.get(r["intent"], 0) + 1
        for intent, count in sorted(intent_counts.items()):
            print(f"  {intent}: {count}")

    return unique_results


if __name__ == "__main__":
    import json
    results = discover("AI tools for teachers", mode="quick")
    print(json.dumps(results[:10], indent=2))
