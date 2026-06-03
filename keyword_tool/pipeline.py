"""
Full Keyword Research Pipeline
===============================
Chains discovery → scoring → output in one call.

Usage:
    from keyword_tool.pipeline import run_pipeline
    results = run_pipeline(
        seed="AI tools for teachers",
        mode="full",          # "full" or "quick"
        run_trends=False,     # True = slower but better trend data
        run_serp=False,       # True = real competition signals
        output_dir="results/"
    )
"""

import os
import csv
import json
from datetime import datetime
from typing import Optional

from keyword_tool.discovery import discover
from keyword_tool.scorer import score_keywords


def run_pipeline(
    seed: str,
    mode: str = "quick",
    run_trends: bool = False,
    run_serp: bool = False,
    output_dir: str = "keyword_tool/results",
    verbose: bool = True,
) -> dict:
    """
    Full keyword research pipeline.

    Args:
        seed:        Seed keyword
        mode:        "quick" (fast, ~2 min) | "full" (thorough, ~15 min)
        run_trends:  Enable pytrends scoring (slower)
        run_serp:    Enable SERP competition checks (slower, rate-limit risk)
        output_dir:  Directory to save output files
        verbose:     Print progress

    Returns:
        dict with keys: keywords_all, tier1, tier2, tier3, output_files
    """
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    slug = seed.replace(" ", "_").replace("/", "-")[:40]

    if verbose:
        print(f"\n{'='*60}")
        print(f" Keyword Research Pipeline")
        print(f" Seed: {seed}")
        print(f" Mode: {mode} | Trends: {run_trends} | SERP: {run_serp}")
        print(f"{'='*60}")

    # ── Step 1: Discovery ────────────────────────────────────────────────────
    raw_keywords = discover(seed, mode=mode, verbose=verbose)

    # ── Step 2: Scoring ──────────────────────────────────────────────────────
    scored = score_keywords(
        raw_keywords,
        run_trends=run_trends,
        run_serp=run_serp,
        verbose=verbose,
    )

    # ── Step 3: Split into tiers ─────────────────────────────────────────────
    tier1 = [k for k in scored if k["tier"].startswith("Tier 1")]
    tier2 = [k for k in scored if k["tier"].startswith("Tier 2")]
    tier3 = [k for k in scored if k["tier"].startswith("Tier 3")]

    # ── Step 4: Write outputs ────────────────────────────────────────────────
    fields_base = ["keyword", "intent", "tier", "opportunity_score",
                   "trend_score", "competition_score", "intent_value", "source"]
    fields_serp = fields_base + ["serp_ads", "serp_results", "big_brands"]
    fields = fields_serp if run_serp else fields_base

    # Full scored CSV
    scored_file = os.path.join(output_dir, f"keywords_scored_{slug}_{timestamp}.csv")
    with open(scored_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(scored)

    # Tier 1 shortlist CSV
    t1_file = os.path.join(output_dir, f"tier1_quickwins_{slug}_{timestamp}.csv")
    with open(t1_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(tier1)

    # Summary report TXT
    summary_file = os.path.join(output_dir, f"summary_{slug}_{timestamp}.txt")
    _write_summary(summary_file, seed, scored, tier1, tier2, tier3, timestamp)

    output_files = {
        "keywords_scored": scored_file,
        "tier1_quickwins": t1_file,
        "summary": summary_file,
    }

    if verbose:
        print(f"\n{'='*60}")
        print(f" Pipeline complete!")
        print(f" Total keywords: {len(scored)}")
        print(f" Tier 1 (Quick Wins): {len(tier1)}")
        print(f" Tier 2 (Medium Term): {len(tier2)}")
        print(f" Tier 3 (Authority): {len(tier3)}")
        print(f"\n Output files:")
        for label, path in output_files.items():
            print(f"  {label}: {path}")
        print(f"{'='*60}")

    return {
        "keywords_all": scored,
        "tier1": tier1,
        "tier2": tier2,
        "tier3": tier3,
        "output_files": output_files,
        "seed": seed,
        "timestamp": timestamp,
    }


def _write_summary(path, seed, scored, tier1, tier2, tier3, timestamp):
    """Write a human-readable summary report."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"KEYWORD RESEARCH SUMMARY\n")
        f.write(f"{'='*60}\n")
        f.write(f"Seed keyword : {seed}\n")
        f.write(f"Generated    : {timestamp}\n")
        f.write(f"Total keywords found: {len(scored)}\n\n")

        f.write(f"TIER BREAKDOWN\n")
        f.write(f"{'-'*40}\n")
        f.write(f"Tier 1 — Quick Wins  : {len(tier1):>4}  (target first)\n")
        f.write(f"Tier 2 — Medium Term : {len(tier2):>4}  (build up to)\n")
        f.write(f"Tier 3 — Authority   : {len(tier3):>4}  (long-term goal)\n\n")

        f.write(f"INTENT BREAKDOWN\n")
        f.write(f"{'-'*40}\n")
        intents = {}
        for k in scored:
            intents[k["intent"]] = intents.get(k["intent"], 0) + 1
        for intent, count in sorted(intents.items(), key=lambda x: -x[1]):
            f.write(f"  {intent:<20}: {count}\n")

        f.write(f"\nTOP 20 TIER 1 KEYWORDS (by opportunity score)\n")
        f.write(f"{'-'*60}\n")
        f.write(f"{'#':<4} {'Keyword':<45} {'Score':<8} {'Intent'}\n")
        f.write(f"{'-'*60}\n")
        for i, kw in enumerate(tier1[:20], 1):
            f.write(
                f"{i:<4} {kw['keyword'][:44]:<45} "
                f"{kw['opportunity_score']:<8.1f} {kw['intent']}\n"
            )

        if tier2:
            f.write(f"\nTOP 10 TIER 2 KEYWORDS\n")
            f.write(f"{'-'*60}\n")
            for i, kw in enumerate(tier2[:10], 1):
                f.write(
                    f"{i:<4} {kw['keyword'][:44]:<45} "
                    f"{kw['opportunity_score']:<8.1f} {kw['intent']}\n"
                )

        f.write(f"\n{'='*60}\n")
        f.write(f"Next steps:\n")
        f.write(f"1. Validate Tier 1 keywords in Google Keyword Planner\n")
        f.write(f"2. Search each Tier 1 keyword — check if top results are thin\n")
        f.write(f"3. Build content around top 5 Tier 1 commercial/transactional keywords first\n")
        f.write(f"4. Run interceptor.py on top competitor domains for traffic interception targets\n")
