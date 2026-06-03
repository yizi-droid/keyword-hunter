## Context
- Tool: local keyword research generator, one HTML report per vertical niche
- Input: seed keyword (e.g. "K-12 teacher tools") → system expands → pulls real DataForSEO data
- Output: self-contained HTML file with keyword table (volume, CPC, competition, intent)
- Data source: DataForSEO API (already authenticated: liuyizi000@gmail.com)
- User runs from terminal: python keyword_hunter.py "K-12 teacher tools"

## Plan

### 1. Build keyword_hunter.py CLI tool
Single Python script. Takes seed keyword as CLI arg.
Steps inside the script:
  a) Seed expansion via DataForSEO Keywords for Site or Related Keywords API
  b) Bulk volume fetch: search volume + CPC + competition for all expanded keywords
  c) Intent classification: rule-based (informational / commercial / transactional / navigational)
  d) HTML report generation: self-contained single-file HTML, sortable table + summary stats
→ /workspace/keyword_hunter.py

*Considered: Flask web app (user chose local tool), separate step files (less portable for a CLI)*

### 2. HTML template (embedded in script)
Inline CSS + JS. Sortable columns, color-coded competition, intent badges.
No external dependencies — file opens in any browser offline.
→ embedded in keyword_hunter.py

### 3. Test run with seed word
Run: python keyword_hunter.py "K-12 teacher tools"
Verify: HTML opens correctly, data populated, table sortable
→ /workspace/reports/k12_teacher_tools_YYYYMMDD.html

## Risks
- Related keywords endpoint may differ — fallback: suffix-based expansion (best X, X for beginners, X tips, X tools)
- API rate limit — mitigation: batch 100 keywords per request (proven pattern)
- Broad seed → too many keywords — mitigation: cap 50, sort by volume desc
