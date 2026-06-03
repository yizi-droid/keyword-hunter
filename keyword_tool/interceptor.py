"""
Competitor Traffic Interception Module
=======================================
Given a competitor domain or URL:
  1. Crawl their sitemap (or fallback: depth-2 internal link crawl)
  2. Extract page titles + H1/H2 headings → these ARE their ranking keywords
  3. For each extracted keyword, check if the page content is "thin"
     (word count, heading depth, freshness signals)
  4. Score each page by interception opportunity:
     thin content + ranking signal = your content can win
  5. Output: interception_targets.csv — ranked list of keywords to target

Usage:
    from keyword_tool.interceptor import intercept
    targets = intercept("teachertech.com")
"""

import re
import time
import random
import csv
import os
import requests
from datetime import datetime
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]

REQUEST_TIMEOUT = 12
MAX_PAGES_PER_SITE = 60
MIN_DELAY = 1.0
MAX_DELAY = 2.5


def _headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }


def _polite_sleep():
    time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))


# ---------------------------------------------------------------------------
# URL normalization
# ---------------------------------------------------------------------------

def _normalize_domain(domain: str) -> str:
    """Ensure domain has https:// prefix."""
    domain = domain.strip().rstrip("/")
    if not domain.startswith("http"):
        domain = "https://" + domain
    return domain


def _same_domain(url: str, base_domain: str) -> bool:
    """Check if a URL belongs to the same domain."""
    try:
        parsed_url = urlparse(url)
        parsed_base = urlparse(base_domain)
        return parsed_url.netloc.replace("www.", "") == parsed_base.netloc.replace("www.", "")
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Sitemap fetcher
# ---------------------------------------------------------------------------

def _fetch_sitemap_urls(base_url: str, verbose: bool = True) -> List[str]:
    """
    Try to fetch URLs from sitemap.xml (including sitemap index files).
    Returns list of page URLs.
    """
    sitemap_candidates = [
        urljoin(base_url, "/sitemap.xml"),
        urljoin(base_url, "/sitemap_index.xml"),
        urljoin(base_url, "/sitemap-index.xml"),
        urljoin(base_url, "/post-sitemap.xml"),
        urljoin(base_url, "/page-sitemap.xml"),
    ]

    all_urls = []

    for sitemap_url in sitemap_candidates:
        try:
            resp = requests.get(sitemap_url, headers=_headers(), timeout=REQUEST_TIMEOUT)
            if resp.status_code != 200:
                continue

            content = resp.text

            # Check for sitemap index (contains <sitemap> tags)
            if "<sitemapindex" in content:
                sub_sitemaps = re.findall(r"<loc>(https?://[^<]+\.xml[^<]*)</loc>", content)
                for sub in sub_sitemaps[:5]:  # limit to 5 sub-sitemaps
                    try:
                        sub_resp = requests.get(sub, headers=_headers(), timeout=REQUEST_TIMEOUT)
                        if sub_resp.status_code == 200:
                            urls = re.findall(r"<loc>(https?://[^<]+)</loc>", sub_resp.text)
                            all_urls.extend([u for u in urls if ".xml" not in u])
                        _polite_sleep()
                    except Exception:
                        continue

            else:
                # Regular sitemap
                urls = re.findall(r"<loc>(https?://[^<]+)</loc>", content)
                all_urls.extend([u for u in urls if ".xml" not in u])

            if all_urls:
                if verbose:
                    print(f"  [Interceptor] Sitemap found: {len(all_urls)} URLs from {sitemap_url}")
                break

        except Exception:
            continue

    return all_urls


# ---------------------------------------------------------------------------
# Fallback: internal link crawler (depth 2)
# ---------------------------------------------------------------------------

def _crawl_internal_links(base_url: str, max_pages: int = MAX_PAGES_PER_SITE,
                           verbose: bool = True) -> List[str]:
    """
    Crawl internal links from homepage up to depth 2.
    Used as fallback when sitemap is unavailable.
    """
    if not BS4_AVAILABLE:
        if verbose:
            print("  [Interceptor] beautifulsoup4 not available — cannot crawl links")
        return []

    visited = set()
    to_visit = [(base_url, 0)]
    found_urls = []

    while to_visit and len(found_urls) < max_pages:
        url, depth = to_visit.pop(0)
        if url in visited or depth > 2:
            continue
        visited.add(url)

        try:
            resp = requests.get(url, headers=_headers(), timeout=REQUEST_TIMEOUT)
            if resp.status_code != 200 or "text/html" not in resp.headers.get("content-type", ""):
                continue

            soup = BeautifulSoup(resp.text, "html.parser")
            found_urls.append(url)

            if depth < 2:
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    full_url = urljoin(base_url, href)
                    if (
                        _same_domain(full_url, base_url)
                        and full_url not in visited
                        and not any(ext in full_url for ext in [".pdf", ".jpg", ".png", ".zip", "#"])
                    ):
                        to_visit.append((full_url, depth + 1))

            _polite_sleep()

        except Exception:
            continue

    if verbose:
        print(f"  [Interceptor] Crawled {len(found_urls)} internal pages (depth ≤ 2)")
    return found_urls


# ---------------------------------------------------------------------------
# Page content analyzer
# ---------------------------------------------------------------------------

def _analyze_page(url: str) -> Optional[Dict]:
    """
    Fetch and analyze a single page for content thinness signals.
    Returns dict with extracted keywords and thinness score.
    """
    if not BS4_AVAILABLE:
        return None

    try:
        resp = requests.get(url, headers=_headers(), timeout=REQUEST_TIMEOUT)
        if resp.status_code != 200:
            return None
        if "text/html" not in resp.headers.get("content-type", ""):
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract title
        title = soup.title.string.strip() if soup.title else ""
        title = re.sub(r"\s*[\|\-–]\s*.+$", "", title).strip()  # remove site name suffix

        # Extract H1
        h1_tags = [h.get_text(strip=True) for h in soup.find_all("h1")]
        h1 = h1_tags[0] if h1_tags else ""

        # Extract H2s
        h2_tags = [h.get_text(strip=True) for h in soup.find_all("h2")]

        # Count words in main content
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        body_text = soup.get_text(separator=" ", strip=True)
        word_count = len(body_text.split())

        # Check for freshness signals (year mentions)
        current_year = datetime.now().year
        has_current_year = str(current_year) in body_text
        has_prev_year = str(current_year - 1) in body_text

        # Thinness score (0-100, higher = thinner = better interception opportunity)
        thinness = 0
        if word_count < 500:
            thinness += 40
        elif word_count < 1000:
            thinness += 25
        elif word_count < 1500:
            thinness += 10
        if len(h2_tags) < 3:
            thinness += 20
        if not has_current_year and not has_prev_year:
            thinness += 20  # content is stale
        if word_count < 300:
            thinness += 20  # very thin

        # Extract candidate keyword from title/H1
        candidate_keyword = h1 if h1 else title

        return {
            "url": url,
            "title": title,
            "h1": h1,
            "h2_count": len(h2_tags),
            "h2_headings": h2_tags[:5],
            "word_count": word_count,
            "has_current_year": has_current_year,
            "thinness_score": min(thinness, 100),
            "candidate_keyword": candidate_keyword,
            "interception_opportunity": thinness >= 30,
        }

    except Exception:
        return None


# ---------------------------------------------------------------------------
# Interception opportunity scorer
# ---------------------------------------------------------------------------

def _interception_score(page_data: Dict) -> float:
    """
    Final interception score: higher = better opportunity to write competing content.
    """
    # Thinness is the primary signal
    score = page_data["thinness_score"] * 0.6

    # Word count bonus (very thin pages are easiest to beat)
    wc = page_data["word_count"]
    if wc < 500:
        score += 30
    elif wc < 1000:
        score += 15
    elif wc < 1500:
        score += 5

    # Staleness bonus
    if not page_data["has_current_year"]:
        score += 10

    return min(score, 100)


# ---------------------------------------------------------------------------
# Main intercept function
# ---------------------------------------------------------------------------

def intercept(
    competitor: str,
    output_dir: str = "keyword_tool/results",
    max_pages: int = MAX_PAGES_PER_SITE,
    verbose: bool = True,
) -> List[Dict]:
    """
    Analyze a competitor domain and return interception opportunities.

    Args:
        competitor:  Domain or URL (e.g. "teachertech.com" or "https://edutopia.org")
        output_dir:  Directory to save results
        max_pages:   Max pages to analyze
        verbose:     Print progress

    Returns:
        List of interception targets, sorted by opportunity score (best first)
    """
    os.makedirs(output_dir, exist_ok=True)
    base_url = _normalize_domain(competitor)
    domain_slug = urlparse(base_url).netloc.replace("www.", "").replace(".", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")

    if verbose:
        print(f"\n{'='*60}")
        print(f" Competitor Interception Analysis")
        print(f" Target: {base_url}")
        print(f"{'='*60}")

    if not BS4_AVAILABLE:
        print("\n  [Interceptor] ERROR: beautifulsoup4 is required.")
        print("  Install with: pip install beautifulsoup4")
        return []

    # Step 1: Get page URLs
    if verbose:
        print("\n[1/3] Discovering competitor pages...")

    urls = _fetch_sitemap_urls(base_url, verbose=verbose)

    if not urls:
        if verbose:
            print("  No sitemap found — falling back to internal link crawl...")
        urls = _crawl_internal_links(base_url, max_pages=max_pages, verbose=verbose)

    if not urls:
        if verbose:
            print("  [Interceptor] Could not discover any pages. Check the domain.")
        return []

    # Filter to content pages (skip tag/category/author pages)
    content_urls = [
        u for u in urls
        if not any(skip in u for skip in [
            "/tag/", "/category/", "/author/", "/page/", "?", "#",
            "/wp-content/", "/feed/", "/comments/",
        ])
    ][:max_pages]

    if verbose:
        print(f"  → Analyzing {len(content_urls)} content pages")

    # Step 2: Analyze each page
    if verbose:
        print("\n[2/3] Analyzing page content (word count, headings, freshness)...")

    page_analyses = []
    for i, url in enumerate(content_urls):
        if verbose and i % 10 == 0:
            print(f"  Page {i+1}/{len(content_urls)}: {url[:60]}")
        data = _analyze_page(url)
        if data and data["candidate_keyword"]:
            data["interception_score"] = _interception_score(data)
            page_analyses.append(data)
        _polite_sleep()

    # Step 3: Sort and filter targets
    if verbose:
        print(f"\n[3/3] Ranking interception targets...")

    targets = [p for p in page_analyses if p["interception_opportunity"]]
    targets.sort(key=lambda x: x["interception_score"], reverse=True)

    # Write output CSV
    output_file = os.path.join(
        output_dir, f"interception_targets_{domain_slug}_{timestamp}.csv"
    )
    fields = [
        "interception_score", "candidate_keyword", "url", "title",
        "word_count", "h2_count", "has_current_year", "thinness_score",
    ]
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(targets)

    if verbose:
        print(f"\n{'='*60}")
        print(f" Interception analysis complete!")
        print(f" Pages analyzed : {len(page_analyses)}")
        print(f" Interception targets: {len(targets)}")
        print(f"\n Top 5 opportunities:")
        for i, t in enumerate(targets[:5], 1):
            print(f"  {i}. [{t['interception_score']:.0f}/100] {t['candidate_keyword'][:50]}")
            print(f"     {t['word_count']} words | {t['h2_count']} H2s | URL: {t['url'][:55]}")
        print(f"\n Output: {output_file}")
        print(f"{'='*60}")

    return targets


if __name__ == "__main__":
    # Quick test
    results = intercept("edutopia.org", max_pages=10)
