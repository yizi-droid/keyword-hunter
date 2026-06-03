# 🔍 Keyword Hunter

> Free keyword research tool. Same data as Semrush. $0/month.

Semrush charges $199/month. Ahrefs charges $299. Both get their core keyword data from **Google Keyword Planner** — which is completely free.

Keyword Hunter skips the middleman. You export from Google, run one script, get a full keyword report sorted by opportunity score.

---

## How it works

1. **Export from Google Keyword Planner** (free, 5 min) — [step-by-step guide →](tutorial.html)
2. **Run Keyword Hunter** — Mac: double-click `run_mac.command` · Windows: double-click `run_windows.bat`
3. **Open your report** — sortable HTML table with Volume, CPC, Competition, Intent, Opportunity Score

---

## Download

**[⬇ Download keyword-hunter-v1.0.zip](https://github.com/yizi-droid/keyword-hunter/releases/latest)**

Unzip anywhere. Double-click the launcher for your OS. No coding required.

Requires: Python 3.9+ · The launcher installs the one dependency (`requests`) automatically.

---

## What's in the report

| Column | What it means |
|---|---|
| Volume | Monthly searches (Google data) |
| CPC | Advertiser bid — signals commercial value |
| Competition | Paid search saturation (Low / Medium / High) |
| Intent | Informational / Commercial / Transactional / Navigational |
| Opportunity Score | Composite 0–100: Volume + CPC + Low Competition |
| Tier | 1 = write first · 2 = content calendar · 3 = skip for now |

---

## Why not just use Semrush?

For niche specialists — pet health, K-12 education, B2B SaaS, legal, finance — you don't need 10 million keywords. You need the **50–200 keywords your audience actually searches**, scored and ranked.

That's a 5-minute CSV export and a 30-second script run. Total cost: $0.

> Semrush = Google keyword data + dashboard + $199/month
> Keyword Hunter = Google keyword data + smarter scoring + $0

---

## Usage (advanced / command line)

```bash
# CSV mode (free, always works)
python keyword_hunter.py --csv your_export.csv "your niche keyword"

# API mode (requires DataForSEO key, ~$1–5 per session)
python keyword_hunter.py "your niche keyword"
```

Output: `reports/<slug>_YYYYMMDD.html` — self-contained, no server needed.

---

## Files

```
keyword_hunter.py          — core tool (~500 lines, no external deps except requests)
run_mac.command            — Mac launcher (double-click)
run_windows.bat            — Windows launcher (double-click)
tutorial.html              — how to get free keyword data from Google
seo-101.html               — plain-English guide to all metrics
keyword-hunter-landing.html — overview / landing page
reports/                   — generated reports saved here
```

---

## License

MIT — free to use, modify, share.

Built to prove a point: **you don't need a subscription to do keyword research.**
