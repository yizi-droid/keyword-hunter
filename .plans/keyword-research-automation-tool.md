# SEO Keyword Research Automation Tool

## Context
- User: Chinese native speaker, North American English market, zero existing site
- Niche locked: K-12 Teacher AI Tools (scored 9.0/10)
- Need: Cloud-runnable tool (no local install), English codebase, Chinese interaction
- Three modules: keyword discovery + full pipeline + competitor traffic interception
- Data source: free/public only (Google autocomplete, PAA, SERP scraping, competitor page analysis)
- Deliverable: reusable Python tool the user can run here anytime with a new seed keyword or competitor URL

---

## Plan

### 1. Keyword Discovery Engine
Build a Python module that takes a seed keyword and returns: Google autocomplete variants (26 alphabet + question prefix combos), People Also Ask patterns (simulated from search result scraping), related searches. Deduplicate, clean, and tag by intent (informational / commercial / navigational / transactional).
→ `keyword_tool/discovery.py`

*Considered: Using paid APIs (user wants free), scraping live Google (rate limits, CAPTCHAs — use request patterns that mimic organic traffic with delays), static keyword lists (not dynamic enough).*

**If** Google returns CAPTCHA → fall back to DataForSEO free tier (no key needed for limited calls) or cached PAA patterns from the research step.

### 2. Scoring & Prioritization Pipeline
Chain discovery output into a scoring engine: estimate relative search volume via Google Trends comparison (pytrends, free), estimate competition via SERP analysis (count ads, check DA of top-5 results via free Moz API or heuristic), score each keyword on: volume signal + competition + intent value. Output ranked CSV with Tier 1/2/3 labels.
→ `keyword_tool/pipeline.py`, `keyword_tool/scorer.py`

*Considered: Keyword Planner scraping (requires Ads account, fragile), hardcoded volume estimates (not dynamic), only using pytrends (trends ≠ volume — needs SERP signal too).*

**Critical:** pytrends has rate limits — build in 2-3s delays between requests; batch keywords in groups of 5.

### 3. Competitor Traffic Interception Module
Input: competitor URL or domain. Steps: (1) crawl competitor's sitemap or top linked pages, (2) extract all H1/H2 headings + page titles → these are their ranking keywords, (3) search each extracted keyword, check if competitor ranks in top 3, (4) score by "content thinness" (word count, heading depth, freshness) — thin content on a ranking page = interception opportunity, (5) output "interception shortlist": keywords where competitor ranks but content is weak.
→ `keyword_tool/interceptor.py`

*Considered: Using Ahrefs/Semrush (user wants free), only checking homepage (misses deep content pages), manual competitor analysis (not scalable).*

**Assumption:** Competitor sitemap is publicly accessible. If not, fall back to crawling internal links from homepage up to depth-2.

### 4. CLI Runner + Output Formatter
Wrap all three modules in a clean CLI interface: `python run.py --seed "AI tools for teachers" --competitor "teachertech.com" --output results/`. Produce: `keywords_discovery.csv`, `keywords_scored.csv`, `interception_targets.csv`, `summary_report.txt`.
→ `keyword_tool/run.py`, `keyword_tool/formatter.py`

*Considered: Jupyter notebook interface (harder to rerun), web UI (overkill for this stage), single monolithic script (not modular, hard to maintain).*

---

## Risks
- Google autocomplete scraping may hit rate limits → mitigation: randomized delays (1-3s), rotate user agents, graceful retry logic
- pytrends quota exceeded → mitigation: cache results locally, batch requests, exponential backoff
- Competitor has no sitemap → mitigation: crawl up to depth-2 internal links as fallback
- SERP structure changes → mitigation: use multiple extraction patterns with fallbacks
