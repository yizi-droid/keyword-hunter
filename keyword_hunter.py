#!/usr/bin/env python3
"""
Keyword Hunter — Vertical Niche Keyword Research Tool
======================================================
Two modes:

  MODE 1 — DataForSEO API (requires account balance)
    python keyword_hunter.py "K-12 teacher tools"

  MODE 2 — Google Keyword Planner CSV import (free, no API balance needed)
    python keyword_hunter.py --csv your_export.csv "K-12 teacher tools"

    How to get the CSV:
      1. Go to ads.google.com → Tools → Keyword Planner → Discover new keywords
      2. Enter your seed keywords → Get results
      3. Download keyword ideas (top right button) → save as CSV
      4. Run: python keyword_hunter.py --csv keyword_ideas.csv "K-12 teacher tools"

Output: reports/<slug>_YYYYMMDD.html  (self-contained, opens in any browser offline)
"""

import sys
import os
import json
import time
import re
import math
import csv
import io
import requests
from datetime import datetime

# ── Config ──────────────────────────────────────────────────────────────────
API_LOGIN = "liuyizi000@gmail.com"
API_PASS  = "48133ba9c301d5cd"
BASE_URL  = "https://api.dataforseo.com/v3"
LOCATION  = 2840   # United States
LANGUAGE  = "en"
MAX_KEYWORDS = 50

# ── Intent classification ────────────────────────────────────────────────────
INFORMATIONAL = [
    r"\bwhat\b", r"\bhow\b", r"\bwhy\b", r"\bwhen\b", r"\bwhere\b",
    r"\bguide\b", r"\btips\b", r"\bideas\b", r"\bexamples?\b", r"\btutorial\b",
    r"\blearn\b", r"\bunderstand\b", r"\bexplain\b", r"\bbenefits?\b",
    r"\bdifference\b", r"\bvs\.?\b", r"\bcompar\b"
]
TRANSACTIONAL = [
    r"\bbuy\b", r"\bpurchase\b", r"\bprice\b", r"\bcost\b", r"\bcheap\b",
    r"\bdiscount\b", r"\bdeal\b", r"\bshop\b", r"\border\b", r"\bsubscri\b",
    r"\bdownload\b", r"\bget\b.*\bfree\b", r"\bfree trial\b"
]
COMMERCIAL = [
    r"\bbest\b", r"\btop\b", r"\breview\b", r"\brating\b", r"\brecommend\b",
    r"\bcompar\b", r"\balternative\b", r"\bvs\b", r"\bpros? and cons?\b",
    r"\bworth it\b", r"\blegit\b"
]

def classify_intent(keyword):
    kw = keyword.lower()
    if any(re.search(p, kw) for p in TRANSACTIONAL):
        return "Transactional"
    if any(re.search(p, kw) for p in COMMERCIAL):
        return "Commercial"
    if any(re.search(p, kw) for p in INFORMATIONAL):
        return "Informational"
    return "Navigational"

INTENT_COLOR = {
    "Informational":  "#3b82f6",
    "Commercial":     "#f59e0b",
    "Transactional":  "#10b981",
    "Navigational":   "#8b5cf6",
}

# ── Opportunity score ────────────────────────────────────────────────────────
def opportunity_score(vol, cpc, comp, kd):
    vol_score = min(40, math.log10(max(vol or 1, 1)) / math.log10(100000) * 40)
    cpc_score = min(30, (cpc or 0) / 20 * 30)
    comp_score = 15 * (1 - (comp or 0))
    kd_score   = 15 * (1 - (kd or 50) / 100) if kd is not None else 7.5
    return round(vol_score + cpc_score + comp_score + kd_score, 1)

def competition_label(comp):
    if comp is None: return "—"
    if comp < 0.3: return "Low"
    if comp < 0.7: return "Medium"
    return "High"

def competition_color(comp):
    if comp is None: return "#94a3b8"
    if comp < 0.3: return "#10b981"
    if comp < 0.7: return "#f59e0b"
    return "#ef4444"

def kd_color(kd):
    if kd is None: return "#94a3b8"
    if kd < 30: return "#10b981"
    if kd < 60: return "#f59e0b"
    return "#ef4444"

def trend_sparkline(monthly):
    if not monthly:
        return ""
    vals = [m.get("search_volume", 0) or 0 for m in sorted(monthly, key=lambda x: (x.get("year",0), x.get("month",0)))]
    if not vals or max(vals) == 0:
        return ""
    mx = max(vals)
    bars = "▁▂▃▄▅▆▇█"
    return "".join(bars[int(v/mx*7)] for v in vals[-12:])

# ── MODE 1: DataForSEO ────────────────────────────────────────────────────────
def check_api_balance():
    """Returns True if API balance is sufficient."""
    try:
        resp = requests.get(f"{BASE_URL}/appendix/user_data",
            auth=(API_LOGIN, API_PASS), timeout=10)
        data = resp.json()
        result = (data.get("tasks") or [{}])[0].get("result") or [{}]
        balance = result[0].get("money", {}).get("balance", -1) if result else -1
        return balance >= 0
    except Exception:
        return False

def expand_seed_api(seed: str) -> list:
    """Expand seed via DataForSEO keywords_for_keywords."""
    words = seed.split()
    candidates = [seed]
    if len(words) > 2:
        for i in range(len(words)):
            for j in range(i+1, len(words)+1):
                p = " ".join(words[i:j])
                if p != seed:
                    candidates.append(p)
    short = " ".join(words[-2:]) if len(words) > 2 else seed
    mods = ["best {}", "free {}", "{} for teachers", "{} online", "{} software",
            "{} app", "{} tips", "{} guide", "how to use {}", "{} review",
            "top {}", "{} 2026"]
    candidates += [m.format(short) for m in mods]

    collected = list(dict.fromkeys(candidates))[:8]
    all_kws = []
    for phrase in collected:
        try:
            payload = [{"keywords": [phrase], "location_code": LOCATION, "language_code": LANGUAGE}]
            resp = requests.post(f"{BASE_URL}/keywords_data/google/keywords_for_keywords/live",
                auth=(API_LOGIN, API_PASS), headers={"Content-Type": "application/json"},
                data=json.dumps(payload), timeout=20)
            if resp.status_code == 200:
                task = resp.json().get("tasks", [{}])[0]
                for item in (task.get("result") or []):
                    kw = item.get("keyword", "").strip()
                    if kw:
                        all_kws.append(kw)
        except Exception:
            pass
        time.sleep(0.2)

    seen, unique = set(), []
    for kw in (collected + all_kws):
        k = kw.lower().strip()
        if k and k not in seen:
            seen.add(k)
            unique.append(kw)
    return unique[:MAX_KEYWORDS]

def fetch_volume_api(keywords):
    """Fetch search volume + CPC + competition via DataForSEO."""
    all_results = {}
    for i in range(0, len(keywords), 100):
        batch = keywords[i:i+100]
        payload = [{"keywords": batch, "location_code": LOCATION, "language_code": LANGUAGE}]
        try:
            resp = requests.post(f"{BASE_URL}/keywords_data/google/search_volume/live",
                auth=(API_LOGIN, API_PASS), headers={"Content-Type": "application/json"},
                data=json.dumps(payload), timeout=60)
            if resp.status_code == 200:
                for task in resp.json().get("tasks", []):
                    for item in (task.get("result") or []):
                        kw = item.get("keyword", "")
                        if kw:
                            all_results[kw.lower()] = item
        except Exception as e:
            print(f"  Warning: batch failed: {e}", file=sys.stderr)
        if i + 100 < len(keywords):
            time.sleep(0.5)
    return all_results

def fetch_kd_api(keywords):
    """Fetch keyword difficulty via DataForSEO Labs."""
    result = {}
    try:
        payload = [{"keywords": keywords[:1000], "location_code": LOCATION, "language_code": LANGUAGE}]
        resp = requests.post(f"{BASE_URL}/dataforseo_labs/google/bulk_keyword_difficulty/live",
            auth=(API_LOGIN, API_PASS), headers={"Content-Type": "application/json"},
            data=json.dumps(payload), timeout=60)
        if resp.status_code == 200:
            for task in resp.json().get("tasks", []):
                for res in (task.get("result") or []):
                    for item in (res.get("items") or []):
                        kw = item.get("keyword", "").lower()
                        if kw:
                            result[kw] = item.get("keyword_difficulty")
    except Exception:
        pass
    return result

# ── MODE 2: Google Keyword Planner CSV ───────────────────────────────────────
def parse_gkp_csv(filepath: str) -> dict:
    """
    Parse Google Keyword Planner CSV export.
    Returns dict: {keyword_lower: {search_volume, cpc, competition, monthly_searches}}

    GKP CSV format (English):
    - Skips header rows until row with 'Keyword' column
    - Columns: Keyword, Avg. monthly searches, Competition, Top of page bid (low range), Top of page bid (high range)
    """
    results = {}
    with open(filepath, "r", encoding="utf-8-sig") as f:
        content = f.read()

    # Find the actual header row (GKP adds 2-3 preamble rows)
    lines = content.splitlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "Keyword" in line and ("searches" in line.lower() or "competition" in line.lower()):
            header_idx = i
            break

    if header_idx is None:
        print("  Warning: Could not find header row in CSV. Trying first row.")
        header_idx = 0

    # Parse from header row
    reader = csv.DictReader(io.StringIO("\n".join(lines[header_idx:])))
    for row in reader:
        # Find keyword column (flexible naming)
        kw = (row.get("Keyword") or row.get("keyword") or "").strip().lower()
        if not kw:
            continue

        # Volume: "Avg. monthly searches" or similar
        vol_raw = (row.get("Avg. monthly searches") or
                   row.get("Average monthly searches") or
                   row.get("Avg monthly searches") or "").strip()
        # GKP uses ranges like "1K-10K" or exact numbers
        vol = parse_volume(vol_raw)

        # Competition: Low/Medium/High → 0.15/0.5/0.85
        comp_raw = (row.get("Competition") or row.get("competition") or "").strip().lower()
        comp = {"low": 0.15, "medium": 0.5, "high": 0.85}.get(comp_raw)

        # CPC: average of low/high bid range
        cpc_low  = parse_money(row.get("Top of page bid (low range)") or row.get("Bid low") or "")
        cpc_high = parse_money(row.get("Top of page bid (high range)") or row.get("Bid high") or "")
        cpc = round((cpc_low + cpc_high) / 2, 2) if cpc_low and cpc_high else (cpc_low or cpc_high)

        results[kw] = {
            "search_volume": vol,
            "competition": comp,
            "cpc": cpc,
            "monthly_searches": []  # GKP export doesn't include monthly breakdown
        }

    print(f"  Parsed {len(results)} keywords from CSV")
    return results

def parse_volume(s):
    """Parse GKP volume strings like '8,100' or '1K-10K' or '10K+'."""
    if not s:
        return None
    s = s.strip().replace(",", "")
    # Range like "1K-10K" → midpoint
    m = re.match(r"([\d.]+)K?\s*[-–]\s*([\d.]+)K?", s, re.I)
    if m:
        lo = float(m.group(1)) * (1000 if "k" in s[:s.lower().find("-")].lower() else 1)
        hi = float(m.group(2)) * (1000 if "k" in s[s.lower().find("-"):].lower() else 1)
        return int((lo + hi) / 2)
    # Like "10K+" → 10000
    m2 = re.match(r"([\d.]+)K\+?", s, re.I)
    if m2:
        return int(float(m2.group(1)) * 1000)
    # Plain number
    try:
        return int(float(s))
    except Exception:
        return None

def parse_money(s):
    """Parse money string like '$2.73' or '2.73'."""
    if not s:
        return None
    s = s.strip().replace("$", "").replace(",", "")
    try:
        return float(s)
    except Exception:
        return None

# ── Build row data ────────────────────────────────────────────────────────────
def build_row_data(kw_str, vol_data, kd_data):
    key   = kw_str.lower().strip()
    item  = vol_data.get(key, {})
    vol   = item.get("search_volume")
    cpc   = item.get("cpc")
    comp  = item.get("competition")
    monthly = item.get("monthly_searches") or []
    kd    = kd_data.get(key)
    intent = classify_intent(kw_str)
    score  = opportunity_score(vol, cpc, comp, kd)
    if score >= 55:  tier, tier_label = 1, "Tier 1"
    elif score >= 35: tier, tier_label = 2, "Tier 2"
    else:             tier, tier_label = 3, "Tier 3"
    return {
        "keyword":      kw_str,
        "keyword_lower": key,
        "vol":          vol,
        "cpc":          cpc,
        "comp":         comp,
        "comp_label":   competition_label(comp),
        "comp_color":   competition_color(comp),
        "kd":           kd,
        "kd_color":     kd_color(kd),
        "intent":       intent,
        "intent_color": INTENT_COLOR[intent],
        "score":        score,
        "spark":        trend_sparkline(monthly),
        "tier":         tier,
        "tier_label":   tier_label,
    }

# ── HTML template ─────────────────────────────────────────────────────────────
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Keyword Hunter — {title}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0f172a; color: #e2e8f0; min-height: 100vh; }}
  .header {{ background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); border-bottom: 1px solid #334155; padding: 32px 40px; }}
  .header h1 {{ font-size: 24px; font-weight: 700; color: #f8fafc; margin-bottom: 6px; }}
  .header p {{ font-size: 14px; color: #94a3b8; }}
  .source-badge {{ display: inline-block; background: {source_color}; color: #fff; font-size: 11px; font-weight: 700; padding: 2px 10px; border-radius: 20px; margin-left: 10px; vertical-align: middle; }}
  .stats-row {{ display: flex; gap: 20px; padding: 24px 40px; background: #1e293b; border-bottom: 1px solid #334155; flex-wrap: wrap; }}
  .stat-card {{ background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 16px 20px; min-width: 140px; }}
  .stat-card .val {{ font-size: 22px; font-weight: 700; color: #f8fafc; }}
  .stat-card .lbl {{ font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 4px; }}
  .controls {{ padding: 16px 40px; background: #1e293b; border-bottom: 1px solid #334155; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .controls input {{ background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 8px 14px; color: #e2e8f0; font-size: 13px; width: 260px; outline: none; }}
  .controls input:focus {{ border-color: #6366f1; }}
  .controls select {{ background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 8px 14px; color: #e2e8f0; font-size: 13px; outline: none; cursor: pointer; }}
  .controls label {{ font-size: 12px; color: #94a3b8; }}
  .table-wrap {{ padding: 20px 40px 40px; overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  thead th {{ background: #1e293b; color: #94a3b8; font-weight: 600; text-transform: uppercase; font-size: 11px; letter-spacing: 0.06em; padding: 10px 14px; text-align: left; cursor: pointer; user-select: none; white-space: nowrap; border-bottom: 2px solid #334155; position: sticky; top: 0; z-index: 10; }}
  thead th:hover {{ color: #e2e8f0; }}
  thead th .sort-icon {{ margin-left: 4px; opacity: 0.4; }}
  thead th.sorted .sort-icon {{ opacity: 1; color: #6366f1; }}
  tbody tr {{ border-bottom: 1px solid #1e293b; transition: background 0.1s; }}
  tbody tr:hover {{ background: #1e293b; }}
  tbody td {{ padding: 10px 14px; vertical-align: middle; }}
  .kw-cell {{ font-weight: 500; color: #f1f5f9; max-width: 300px; word-break: break-word; }}
  .vol {{ font-weight: 600; color: #f8fafc; }}
  .cpc {{ color: #10b981; font-weight: 500; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 20px; font-size: 11px; font-weight: 600; color: #fff; }}
  .comp-bar {{ display: flex; align-items: center; gap: 8px; }}
  .comp-track {{ width: 60px; height: 6px; background: #1e293b; border-radius: 3px; overflow: hidden; }}
  .comp-fill {{ height: 100%; border-radius: 3px; }}
  .score {{ font-weight: 700; font-size: 14px; }}
  .spark {{ font-family: monospace; font-size: 13px; letter-spacing: -1px; color: #6366f1; }}
  .tier {{ font-size: 10px; font-weight: 700; padding: 2px 7px; border-radius: 4px; }}
  .tier-1 {{ background: #fef3c7; color: #92400e; }}
  .tier-2 {{ background: #dbeafe; color: #1e40af; }}
  .tier-3 {{ background: #f1f5f9; color: #475569; }}
  .empty {{ text-align: center; padding: 60px; color: #475569; font-size: 14px; }}
  .footer {{ padding: 20px 40px; color: #475569; font-size: 12px; border-top: 1px solid #1e293b; }}
  .howto {{ background: #1a1f35; border: 1px solid #334155; border-left: 3px solid #6366f1; border-radius: 8px; padding: 16px 20px; margin: 0 40px 20px; font-size: 13px; color: #94a3b8; display: {howto_display}; }}
  .howto strong {{ color: #e2e8f0; }}
</style>
</head>
<body>
<div class="header">
  <h1>Keyword Hunter — {title} <span class="source-badge">{source_label}</span></h1>
  <p>Generated {date} · {total} keywords · Location: United States</p>
</div>
<div class="howto">
  <strong>No API data?</strong> Export keywords from Google Keyword Planner (free) → run:
  <code style="background:#0f172a;padding:2px 6px;border-radius:4px;color:#a5b4fc">python keyword_hunter.py --csv your_export.csv "{title}"</code>
</div>
<div class="stats-row">
  <div class="stat-card"><div class="val">{total}</div><div class="lbl">Total Keywords</div></div>
  <div class="stat-card"><div class="val">{with_volume}</div><div class="lbl">With Search Data</div></div>
  <div class="stat-card"><div class="val">{avg_vol}</div><div class="lbl">Avg Monthly Volume</div></div>
  <div class="stat-card"><div class="val">{avg_cpc}</div><div class="lbl">Avg CPC</div></div>
  <div class="stat-card"><div class="val">{top_opportunity}</div><div class="lbl">Top Opportunity Score</div></div>
</div>
<div class="controls">
  <label>Filter:</label>
  <input type="text" id="search-box" placeholder="Search keywords..." oninput="filterTable()">
  <label>Intent:</label>
  <select id="intent-filter" onchange="filterTable()">
    <option value="">All Intents</option>
    <option>Informational</option>
    <option>Commercial</option>
    <option>Transactional</option>
    <option>Navigational</option>
  </select>
  <label>Min Volume:</label>
  <select id="vol-filter" onchange="filterTable()">
    <option value="0">Any</option>
    <option value="100">100+</option>
    <option value="500">500+</option>
    <option value="1000">1,000+</option>
    <option value="5000">5,000+</option>
  </select>
  <label>Tier:</label>
  <select id="tier-filter" onchange="filterTable()">
    <option value="0">All Tiers</option>
    <option value="1">Tier 1 (High Opportunity)</option>
    <option value="2">Tier 2 (Medium)</option>
    <option value="3">Tier 3 (Low)</option>
  </select>
  <span id="row-count" style="margin-left:auto;font-size:12px;color:#64748b;"></span>
</div>
<div class="table-wrap">
<table id="kw-table">
<thead>
  <tr>
    <th onclick="sortTable(0)" data-col="0">Keyword <span class="sort-icon">↕</span></th>
    <th onclick="sortTable(1)" data-col="1">Volume <span class="sort-icon">↕</span></th>
    <th onclick="sortTable(2)" data-col="2">CPC <span class="sort-icon">↕</span></th>
    <th onclick="sortTable(3)" data-col="3">Competition <span class="sort-icon">↕</span></th>
    <th onclick="sortTable(4)" data-col="4">KD <span class="sort-icon">↕</span></th>
    <th onclick="sortTable(5)" data-col="5">Intent <span class="sort-icon">↕</span></th>
    <th onclick="sortTable(6)" data-col="6">Opportunity <span class="sort-icon">↕</span></th>
    <th>Trend</th>
    <th onclick="sortTable(8)" data-col="8">Priority <span class="sort-icon">↕</span></th>
  </tr>
</thead>
<tbody id="table-body"></tbody>
</table>
<div id="empty-msg" class="empty" style="display:none">No keywords match your filters.</div>
</div>
<div class="footer">
  Data source: {source_label} · {date} · Opportunity = volume + CPC value + low competition + low KD
</div>
<script>
const rawData = {json_data};
let sortCol = 6, sortAsc = false;

function renderRows(data) {{
  const tbody = document.getElementById('table-body');
  const empty = document.getElementById('empty-msg');
  document.getElementById('row-count').textContent = data.length + ' keywords';
  if (!data.length) {{ tbody.innerHTML=''; empty.style.display='block'; return; }}
  empty.style.display = 'none';
  tbody.innerHTML = data.map(r => `
    <tr>
      <td class="kw-cell">${{r.keyword}}</td>
      <td class="vol">${{r.vol ? r.vol.toLocaleString() : '<span style="color:#475569">—</span>'}}</td>
      <td class="cpc">${{r.cpc ? '$'+r.cpc.toFixed(2) : '<span style="color:#475569">—</span>'}}</td>
      <td>
        <div class="comp-bar">
          <div class="comp-track"><div class="comp-fill" style="width:${{(r.comp||0)*100}}%;background:${{r.comp_color}}"></div></div>
          <span style="color:${{r.comp_color}};font-size:12px">${{r.comp_label}}</span>
        </div>
      </td>
      <td><span style="color:${{r.kd_color}};font-weight:600">${{r.kd !== null && r.kd !== undefined ? r.kd : '<span style=\"color:#475569\">—</span>'}}</span></td>
      <td><span class="badge" style="background:${{r.intent_color}}">${{r.intent}}</span></td>
      <td><span class="score" style="color:${{r.score>=60?'#10b981':r.score>=35?'#f59e0b':'#ef4444'}}">${{r.score}}</span></td>
      <td><span class="spark">${{r.spark}}</span></td>
      <td><span class="tier tier-${{r.tier}}">${{r.tier_label}}</span></td>
    </tr>
  `).join('');
}}

function filterTable() {{
  const q = document.getElementById('search-box').value.toLowerCase();
  const intent = document.getElementById('intent-filter').value;
  const minVol = parseInt(document.getElementById('vol-filter').value)||0;
  const tier = parseInt(document.getElementById('tier-filter').value)||0;
  let filtered = rawData.filter(r => {{
    if (q && !r.keyword_lower.includes(q)) return false;
    if (intent && r.intent !== intent) return false;
    if (minVol && (r.vol||0) < minVol) return false;
    if (tier && r.tier !== tier) return false;
    return true;
  }});
  filtered = sortData(filtered, sortCol, sortAsc);
  renderRows(filtered);
}}

function sortData(data, col, asc) {{
  const cols = ['keyword','vol','cpc','comp','kd','intent','score','spark','tier'];
  const key = cols[col];
  return [...data].sort((a,b) => {{
    let av=a[key], bv=b[key];
    if(av===null||av===undefined) av=asc?Infinity:-Infinity;
    if(bv===null||bv===undefined) bv=asc?Infinity:-Infinity;
    if(typeof av==='string') return asc?av.localeCompare(bv):bv.localeCompare(av);
    return asc?av-bv:bv-av;
  }});
}}

function sortTable(col) {{
  if(sortCol===col) sortAsc=!sortAsc; else {{sortCol=col;sortAsc=false;}}
  document.querySelectorAll('thead th').forEach((th,i)=>{{
    th.classList.toggle('sorted',i===col);
    const ic=th.querySelector('.sort-icon');
    if(ic) ic.textContent=i===col?(sortAsc?'↑':'↓'):'↕';
  }});
  filterTable();
}}

sortTable(6); // default sort: Opportunity descending
</script>
</body>
</html>"""

# ── Main generate function ────────────────────────────────────────────────────
def generate_report(seed: str, csv_file: str = None) -> str:
    use_api = (csv_file is None)

    if use_api:
        print(f"\n[1/4] Checking DataForSEO balance...")
        has_balance = check_api_balance()
        if not has_balance:
            print("  Account balance is zero or negative.")
            print("  Falling back to keyword list generation (no volume data).")
            print("  To get real data, either:")
            print("    1. Top up DataForSEO at app.dataforseo.com")
            print("    2. Export CSV from Google Keyword Planner (free) and use --csv flag")
            vol_data, kd_data = {}, {}
        else:
            print("  Balance OK — using DataForSEO API")

        print(f"\n[2/4] Expanding seed: '{seed}'")
        keywords = expand_seed_api(seed)
        print(f"      → {len(keywords)} keywords generated")

        if has_balance:
            print(f"\n[3/4] Fetching search volume & CPC...")
            vol_data = fetch_volume_api(keywords)
            print(f"      → Got data for {len(vol_data)} keywords")

            print(f"\n[4/4] Fetching keyword difficulty...")
            kd_data = fetch_kd_api(keywords)
            print(f"      → Got KD for {len(kd_data)} keywords")

        source_label = "DataForSEO API" if has_balance else "No Data — Add CSV or Top Up"
        source_color = "#6366f1" if has_balance else "#ef4444"
        howto_display = "none" if has_balance else "block"

    else:
        print(f"\n[1/3] Reading Google Keyword Planner CSV: {csv_file}")
        vol_data = parse_gkp_csv(csv_file)
        keywords = list(vol_data.keys())  # use all keywords from CSV
        if not keywords:
            print("  ERROR: No keywords found in CSV. Check the file format.")
            sys.exit(1)
        kd_data = {}
        source_label = "Google Keyword Planner CSV"
        source_color = "#10b981"
        howto_display = "none"

        print(f"\n[2/3] Processing {len(keywords)} keywords from CSV...")
        print(f"\n[3/3] Building HTML report...")

    if use_api:
        print(f"\n[5/5] Building HTML report...")

    rows_data = [build_row_data(kw, vol_data, kd_data) for kw in keywords]
    rows_data = sorted(rows_data, key=lambda r: r["score"], reverse=True)

    with_vol   = [r for r in rows_data if r["vol"]]
    avg_vol    = f"{int(sum(r['vol'] for r in with_vol)/len(with_vol)):,}" if with_vol else "—"
    cpc_vals   = [r["cpc"] for r in rows_data if r["cpc"]]
    avg_cpc    = f"${sum(cpc_vals)/len(cpc_vals):.2f}" if cpc_vals else "—"
    top_score  = max((r["score"] for r in rows_data), default=0)

    slug = re.sub(r"[^a-z0-9]+", "_", seed.lower()).strip("_")
    date_str = datetime.now().strftime("%Y%m%d")
    os.makedirs("/workspace/reports", exist_ok=True)
    out_path = f"/workspace/reports/{slug}_{date_str}.html"

    html = HTML_TEMPLATE.format(
        title          = seed,
        date           = datetime.now().strftime("%B %d, %Y"),
        total          = len(rows_data),
        with_volume    = len(with_vol),
        avg_vol        = avg_vol,
        avg_cpc        = avg_cpc,
        top_opportunity = top_score,
        source_label   = source_label,
        source_color   = source_color,
        howto_display  = howto_display,
        json_data      = json.dumps(rows_data, ensure_ascii=False),
    )

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    return out_path

# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)

    csv_file = None
    if "--csv" in args:
        idx = args.index("--csv")
        if idx + 1 >= len(args):
            print("Error: --csv requires a file path argument")
            sys.exit(1)
        csv_file = args[idx + 1]
        args = args[:idx] + args[idx+2:]

    if not args:
        print("Error: please provide a seed keyword")
        sys.exit(1)

    seed = " ".join(args)
    path = generate_report(seed, csv_file)
    print(f"\n✓ Report saved: {path}")
    print(f"  Open in browser: file://{path}")
