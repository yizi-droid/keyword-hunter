# North America Keyword Research Plan

## Context
- User: Chinese native speaker, targeting North American English market
- Entry point: zero — no niche, no product, no content site yet
- Traffic strategy: SEO / organic (long-term), multi-platform (Google, Amazon, YouTube)
- Deliverable: Full report — niche analysis + keyword data + prioritized action plan

---

## Plan

### 1. Niche Opportunity Scan
Scout trending North American niches using Google Trends signals, Reddit growth data, and SEO industry sources (Exploding Topics, Ahrefs blog, Search Engine Journal). Look for niches with rising search demand, underserved content gaps, and SEO-friendly competition levels.
→ niche_scan.txt (top 10-15 candidate niches with trend signals and notes)

*Considered: Starting with keyword tools directly (no niche direction yet — cart before horse), using social media virality only (viral ≠ SEO opportunity), picking a niche ourselves without data (biased).*

**Assumption:** We evaluate niches across multiple verticals (health, finance, home, tech, hobbies) — user can narrow down after seeing the shortlist.

### 2. Niche Scoring & Shortlist
Score each candidate niche on 4 dimensions: (1) Search volume trend, (2) Competition level (KD), (3) Monetization potential, (4) Content producibility for a new site. Produce a ranked shortlist of 3-5 niches.
→ niche_scoring.csv (scored matrix), niche_chart.png (visual ranking)

*Considered: Scoring by volume alone (ignores competition and monetizability), manual gut-feel ranking (not reproducible).*

### 3. Keyword Deep Dive (Top 3 Niches)
For each shortlisted niche, pull keyword clusters: head terms, long-tail variations, question keywords, and buying-intent terms. Use public data sources (Google Keyword Planner concepts, SEMrush public data, People Also Ask patterns) cross-referenced with research sources.
→ keywords_niche1.csv, keywords_niche2.csv, keywords_niche3.csv

*Considered: Only researching 1 niche (user has no direction yet — options matter), pulling raw volume without intent segmentation (volume without intent is useless for SEO planning).*

**Critical:** If reliable volume/KD data cannot be retrieved programmatically, supplement with manual research findings and flag data confidence level.

### 4. Opportunity Matrix & Priority Map
Combine keyword data into a single opportunity matrix. Apply the "low competition, rising trend, high intent" filter. Produce a priority tier: Tier 1 (quick wins, KD < 20), Tier 2 (medium term, KD 20-40), Tier 3 (authority plays, KD 40+).
→ opportunity_matrix.csv, priority_chart.png

*Considered: Flat keyword list (no prioritization = no actionable guidance), only showing Tier 1 (misses the full content strategy picture).*

### 5. Assemble Full Report
Compose report.md from all step outputs. Sections: Executive Summary, Niche Shortlist & Rationale, Keyword Deep Dive per Niche, Opportunity Matrix, 90-Day SEO Action Plan.
→ report.pdf

*Considered: Delivering only raw data files (not actionable for a user starting from zero), writing report as a step (report is assembly, not a pipeline step).*

---

## Risks
- Public keyword volume data is limited without paid API access — fallback: use trend signals + relative competition indicators + curated research sources
- "Most opportunity" is subjective — mitigation: score on multiple dimensions and show the matrix so user can apply their own weights
- Niche landscape shifts — all data timestamped to June 2026; recommend re-scan in 3-6 months
