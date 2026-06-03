## Context
- Existing niche shortlist: top 3 from niche_scoring.csv → AI K-12 Teachers, AI Tools for Professions, Pet Mental Health
- Current keyword_deep_dive step uses AI estimates for volume/KD/CPC — not real data
- Goal: replace with DataForSEO Keywords Data API (Google source, same as Semrush origin)
- User has no DataForSEO account yet; needs login + API key first

## Plan

### 1. Rewrite keyword_deep_dive step with DataForSEO API
Replace the researcher specialist with inline Python code that:
- Calls DataForSEO `keywords_data/google/search_volume/live` endpoint
- Takes keyword list for top 3 niches, returns: search_volume, competition, cpc
- Saves real data to keywords_niche1/2/3.csv with actual numbers
→ keywords_niche1.csv, keywords_niche2.csv, keywords_niche3.csv (real data)

*Considered: Keep researcher specialist (rejects — AI still guessing), use Google Keyword Planner (rejects — range only, no exact numbers)*

**Critical:** User must provide DataForSEO login + password (API uses HTTP Basic Auth). Cannot run without credentials.

### 2. Rewrite opportunity_matrix step to use real numbers
Tier logic currently based on estimated scores — update to use actual search_volume thresholds:
- Tier 1: volume ≥ 1000, competition ≤ 0.4
- Tier 2: volume 300-999 OR competition 0.4-0.7
- Tier 3: volume < 300 OR competition > 0.7
→ opportunity_matrix.csv, priority_chart.png (real data)

*Considered: Keep existing thresholds (rejects — built on fake numbers)*

### 3. Regenerate report with real data
Re-run ASSEMBLE with updated CSVs, replace all "estimated" labels with real values.
→ report.pdf

*Considered: Patch existing report (rejects — numbers throughout are wrong, full rewrite cleaner)*

## Risks
- DataForSEO API auth fails → check login/password, confirm account is activated
- Some keywords return volume=0 → means truly low volume, keep in data as signal
- API rate limits → free tier allows ~100 req/min, more than enough for this batch
