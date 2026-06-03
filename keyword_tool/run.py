"""
SEO Keyword Research Tool — CLI Runner
========================================
Three-in-one: keyword discovery + scoring pipeline + competitor interception.

USAGE EXAMPLES
--------------

1. Quick keyword discovery only:
   python keyword_tool/run.py --seed "AI tools for teachers"

2. Full pipeline with scoring:
   python keyword_tool/run.py --seed "AI tools for teachers" --mode full

3. Competitor interception only:
   python keyword_tool/run.py --competitor "edutopia.org"

4. Full run — pipeline + interception:
   python keyword_tool/run.py --seed "AI tools for teachers" --competitor "edutopia.org"

5. With real Google Trends data (slower):
   python keyword_tool/run.py --seed "AI tools for teachers" --trends

6. With real SERP competition checks (slower, rate-limit risk):
   python keyword_tool/run.py --seed "AI tools for teachers" --serp

7. Custom output directory:
   python keyword_tool/run.py --seed "AI tools for teachers" --output my_results/

FLAGS
-----
--seed STR        Seed keyword to research
--competitor STR  Competitor domain to analyze (e.g. "edutopia.org")
--mode STR        "quick" (default, ~2 min) | "full" (~15 min, more keywords)
--trends          Enable Google Trends scoring (pytrends required)
--serp            Enable live SERP competition signals
--output STR      Output directory (default: keyword_tool/results/)
--max-pages INT   Max pages to crawl per competitor (default: 60)
"""

import argparse
import sys
import os

# Ensure the workspace root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    parser = argparse.ArgumentParser(
        description="SEO Keyword Research Tool — Discovery + Scoring + Competitor Interception",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--seed", type=str, default=None,
                        help="Seed keyword (e.g. 'AI tools for teachers')")
    parser.add_argument("--competitor", type=str, default=None,
                        help="Competitor domain (e.g. 'edutopia.org')")
    parser.add_argument("--mode", type=str, default="quick",
                        choices=["quick", "full"],
                        help="Discovery mode: quick (fast) | full (thorough)")
    parser.add_argument("--trends", action="store_true",
                        help="Enable Google Trends scoring (requires pytrends)")
    parser.add_argument("--serp", action="store_true",
                        help="Enable live SERP competition checks")
    parser.add_argument("--output", type=str, default="keyword_tool/results",
                        help="Output directory")
    parser.add_argument("--max-pages", type=int, default=60,
                        help="Max pages to crawl per competitor")

    args = parser.parse_args()

    if not args.seed and not args.competitor:
        print("\nERROR: Provide at least --seed or --competitor (or both).\n")
        parser.print_help()
        sys.exit(1)

    print("\n" + "=" * 60)
    print("  SEO Keyword Research Tool")
    print("  github.com/your-repo/keyword-tool")
    print("=" * 60)

    output_files = {}

    # ── Module 1 + 2: Keyword Pipeline ──────────────────────────────────────
    if args.seed:
        try:
            from keyword_tool.pipeline import run_pipeline
            result = run_pipeline(
                seed=args.seed,
                mode=args.mode,
                run_trends=args.trends,
                run_serp=args.serp,
                output_dir=args.output,
                verbose=True,
            )
            output_files.update(result["output_files"])
        except ImportError as e:
            print(f"\nERROR: Missing dependency: {e}")
            print("Run: pip install requests pytrends beautifulsoup4")
            sys.exit(1)

    # ── Module 3: Competitor Interception ────────────────────────────────────
    if args.competitor:
        try:
            from keyword_tool.interceptor import intercept
            targets = intercept(
                competitor=args.competitor,
                output_dir=args.output,
                max_pages=args.max_pages,
                verbose=True,
            )
            if targets:
                slug = args.competitor.replace(".", "_").replace("/", "-")[:30]
                from datetime import datetime
                ts = datetime.now().strftime("%Y%m%d_%H%M")
                output_files["interception"] = os.path.join(
                    args.output, f"interception_targets_{slug}_{ts}.csv"
                )
        except ImportError as e:
            print(f"\nERROR: Missing dependency: {e}")
            print("Run: pip install requests beautifulsoup4")

    # ── Final summary ────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  ALL OUTPUTS")
    print("=" * 60)
    for label, path in output_files.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"  {label:<25} {path}  ({size:,} bytes)")
        else:
            print(f"  {label:<25} {path}  (not created)")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
