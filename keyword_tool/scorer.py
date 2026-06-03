"""
Keyword Scorer
==============
Scores each keyword on three dimensions using free/public signals:

  1. Trend Score      — relative search interest via pytrends (Google Trends)
  2. Competition Score — SERP-based heuristic (ad count, result count, title match)
  3. Intent Value     — commercial/transactional = higher value for affiliate SEO

Final score → Tier 1 (quick win), Tier 2 (medium term), Tier 3 (authority play)
"""

import time
import random
import re
import requests
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Trend scoring via pytrends
# ---------------------------------------------------------------------------

def _get_trend_scores(keywords: List[str], verbose: bool = True) -> Dict[str, float]:
    """
    Get relative trend scores for a batch of keywords using pytrends.
    Returns dict: {keyword: score 0-100}
    Batches in groups of 5 with polite delays.
    """
    try:
        from pytrends.request import TrendReq
    except ImportError:
        if verbose:
            print("  [Scorer] pytrends not installed — using fallback trend scores")
        return {kw: 50.0 for kw in keywords}

    scores = {}
    batch_size = 4  # pytrends max comparison is 5; use 4 to keep one anchor

    # Use first keyword as anchor for relative comparison
    anchor = keywords[0] if keywords else "AI tools"
    batches = [keywords[i:i+batch_size] for i in range(0, len(keywords), batch_size)]

    pytrends = TrendReq(hl="en-US", tz=360, timeout=(8, 25))

    for i, batch in enumerate(batches):
        try:
            kw_list = [anchor] + [kw for kw in batch if kw != anchor][:4]
            pytrends.build_payload(
                kw_list,
                cat=0,
                timeframe="today 12-m",
                geo="US",
            )
            data = pytrends.interest_over_time()
            if data is not None and not data.empty:
                for kw in batch:
                    if kw in data.columns:
                        scores[kw] = float(data[kw].mean())
                    else:
                        scores[kw] = 30.0
            else:
                for kw in batch:
                    scores[kw] = 30.0
        except Exception as e:
            if verbose:
                print(f"  [Scorer] Trends batch {i+1} error: {e} — using fallback")
            for kw in batch:
                scores[kw] = 30.0

        # Polite delay between trend requests
        if i < len(batches) - 1:
            time.sleep(random.uniform(2.5, 4.0))

    return scores


# ---------------------------------------------------------------------------
# Competition scoring via SERP heuristic
# ---------------------------------------------------------------------------

_SERP_CACHE: Dict[str, dict] = {}

def _serp_competition_score(keyword: str) -> Dict:
    """
    Estimate competition for a keyword by fetching Google SERP and analyzing:
    - Number of ads (more ads = more commercial value BUT higher competition)
    - Estimated result count
    - Whether top results are big-brand domains (harder to compete)
    - Title match quality (exact match title in top results = entrenched competitor)

    Returns dict: {competition_score: 0-100 (higher = MORE competitive = WORSE for new site),
                   ad_count, result_estimate, big_brand_count}
    """
    if keyword in _SERP_CACHE:
        return _SERP_CACHE[keyword]

    headers = {
        "User-Agent": random.choice([
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        ]),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    BIG_BRANDS = {
        "wikipedia.org", "youtube.com", "reddit.com", "amazon.com",
        "forbes.com", "nytimes.com", "businessinsider.com", "techcrunch.com",
        "edutopia.org", "teacherspayteachers.com", "commonsensmedia.org",
        "iste.org", "educationweek.org", "scholastic.com",
    }

    try:
        resp = requests.get(
            "https://www.google.com/search",
            params={"q": keyword, "num": 10, "hl": "en", "gl": "us"},
            headers=headers,
            timeout=10,
        )
        html = resp.text

        # Count ads (look for ad markers)
        ad_count = len(re.findall(r'data-text-ad|class="[^"]*uEierd[^"]*"', html))
        ad_count = min(ad_count, 5)

        # Estimate result count
        result_match = re.search(r"About ([\d,]+) results", html)
        result_estimate = 0
        if result_match:
            result_estimate = int(result_match.group(1).replace(",", ""))

        # Check for big brand domains in results
        big_brand_count = sum(1 for brand in BIG_BRANDS if brand in html)

        # Compute competition score (0-100, higher = harder)
        score = 0
        score += min(ad_count * 10, 30)           # Ads signal: max 30 pts
        if result_estimate > 10_000_000:
            score += 30
        elif result_estimate > 1_000_000:
            score += 20
        elif result_estimate > 100_000:
            score += 10
        score += min(big_brand_count * 8, 40)     # Brand dominance: max 40 pts

        result = {
            "competition_score": min(score, 100),
            "ad_count": ad_count,
            "result_estimate": result_estimate,
            "big_brand_count": big_brand_count,
        }
        _SERP_CACHE[keyword] = result
        time.sleep(random.uniform(1.5, 3.0))
        return result

    except Exception:
        return {
            "competition_score": 50,
            "ad_count": 0,
            "result_estimate": 0,
            "big_brand_count": 0,
        }


# ---------------------------------------------------------------------------
# Intent value mapping
# ---------------------------------------------------------------------------

INTENT_VALUE = {
    "transactional": 95,
    "commercial":    85,
    "informational": 55,
    "navigational":  30,
}


# ---------------------------------------------------------------------------
# Tier assignment
# ---------------------------------------------------------------------------

def _assign_tier(final_score: float) -> str:
    """
    Tier 1: Quick wins — high score, go after now
    Tier 2: Medium term — good opportunity, build authority first
    Tier 3: Authority plays — hard, long-term target
    """
    if final_score >= 68:
        return "Tier 1 — Quick Win"
    elif final_score >= 48:
        return "Tier 2 — Medium Term"
    else:
        return "Tier 3 — Authority Play"


# ---------------------------------------------------------------------------
# Main scoring function
# ---------------------------------------------------------------------------

def score_keywords(
    keywords: List[Dict],
    run_trends: bool = False,
    run_serp: bool = False,
    verbose: bool = True,
    max_serp_checks: int = 30,
) -> List[Dict]:
    """
    Score a list of keyword dicts (from discovery.py).

    Args:
        keywords:         List of {keyword, source, intent}
        run_trends:       Fetch Google Trends data (slower, needs pytrends)
        run_serp:         Fetch SERP competition signals (slower, may hit rate limits)
        verbose:          Print progress
        max_serp_checks:  Cap SERP requests to avoid rate limiting

    Returns:
        List of scored dicts with trend_score, competition_score,
        intent_value, final_score, tier
    """
    if verbose:
        print(f"\n[Scorer] Scoring {len(keywords)} keywords...")
        print(f"         run_trends={run_trends}, run_serp={run_serp}")

    # Step 1: Trend scores
    trend_scores = {}
    if run_trends:
        if verbose:
            print("[Scorer] Fetching Google Trends data (batched)...")
        kw_list = [k["keyword"] for k in keywords]
        trend_scores = _get_trend_scores(kw_list, verbose=verbose)
    else:
        # Heuristic fallback: assign based on intent and source
        for kw_dict in keywords:
            base = 40
            if kw_dict["intent"] in ("commercial", "transactional"):
                base += 20
            if kw_dict["source"] == "buying":
                base += 15
            elif kw_dict["source"] == "question":
                base += 5
            trend_scores[kw_dict["keyword"]] = min(base, 100)

    # Step 2: Competition scores
    comp_scores = {}
    serp_data = {}
    if run_serp:
        if verbose:
            print(f"[Scorer] Fetching SERP signals (max {max_serp_checks} keywords)...")
        # Prioritize commercial/transactional for SERP checks
        prioritized = sorted(
            keywords,
            key=lambda k: (
                0 if k["intent"] in ("commercial", "transactional") else 1
            )
        )[:max_serp_checks]
        for i, kw_dict in enumerate(prioritized):
            kw = kw_dict["keyword"]
            if verbose and i % 5 == 0:
                print(f"  SERP check {i+1}/{len(prioritized)}: {kw[:50]}")
            data = _serp_competition_score(kw)
            comp_scores[kw] = data["competition_score"]
            serp_data[kw] = data
    else:
        # Heuristic fallback: estimate competition from keyword characteristics
        for kw_dict in keywords:
            kw = kw_dict["keyword"]
            score = 40  # baseline
            word_count = len(kw.split())
            if word_count >= 5:
                score -= 15   # long-tail = lower competition
            elif word_count <= 2:
                score += 25   # short head terms = higher competition
            if any(w in kw for w in ["best", "top", "review"]):
                score += 10
            if any(w in kw for w in ["2026", "free", "for teachers", "for students"]):
                score -= 10
            comp_scores[kw] = max(10, min(score, 90))

    # Step 3: Compute final scores
    scored = []
    for kw_dict in keywords:
        kw = kw_dict["keyword"]
        trend = trend_scores.get(kw, 40)
        comp = comp_scores.get(kw, 40)
        intent_val = INTENT_VALUE.get(kw_dict["intent"], 50)

        # Final score: higher = better opportunity
        # Invert competition (lower comp = better), blend with trend and intent
        opportunity = (
            trend * 0.30 +
            (100 - comp) * 0.40 +
            intent_val * 0.30
        )

        scored.append({
            "keyword": kw,
            "source": kw_dict["source"],
            "intent": kw_dict["intent"],
            "trend_score": round(trend, 1),
            "competition_score": round(comp, 1),
            "intent_value": round(intent_val, 1),
            "opportunity_score": round(opportunity, 1),
            "tier": _assign_tier(opportunity),
            **({
                "serp_ads": serp_data[kw]["ad_count"],
                "serp_results": serp_data[kw]["result_estimate"],
                "big_brands": serp_data[kw]["big_brand_count"],
            } if kw in serp_data else {}),
        })

    # Sort by opportunity score descending
    scored.sort(key=lambda x: x["opportunity_score"], reverse=True)

    if verbose:
        tier_counts = {}
        for s in scored:
            tier_counts[s["tier"]] = tier_counts.get(s["tier"], 0) + 1
        print(f"\n[Scorer] Scoring complete.")
        for tier, count in sorted(tier_counts.items()):
            print(f"  {tier}: {count} keywords")

    return scored
