#!/bin/bash
# ── Keyword Hunter — Mac Launcher ──────────────────────────────
# Double-click this file to run. No terminal knowledge required.

cd "$(dirname "$0")"

clear
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  🔍 Keyword Hunter — Free Keyword Research"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌  Python 3 not found."
    echo ""
    echo "   Please install it from: https://www.python.org/downloads/"
    echo "   Then double-click this file again."
    echo ""
    read -p "Press Enter to close..."
    exit 1
fi

echo "✓  Python $(python3 --version | cut -d' ' -f2) detected"

# Install requests silently
python3 -m pip install requests --quiet --disable-pip-version-check 2>/dev/null
echo "✓  Dependencies ready"
echo ""

# Ask for CSV
echo "┌─────────────────────────────────────────────"
echo "│  STEP 1 — Drag your Google Keyword Planner"
echo "│           CSV file onto this window,"
echo "│           then press Enter."
echo "│"
echo "│  (No CSV yet? Open tutorial.html in your"
echo "│   browser — 5-minute setup guide.)"
echo "└─────────────────────────────────────────────"
echo ""
read -p "  CSV file path: " CSV_PATH

# Strip quotes from drag-and-drop
CSV_PATH="${CSV_PATH//\'/}"
CSV_PATH="${CSV_PATH//\"/}"
CSV_PATH="${CSV_PATH# }"
CSV_PATH="${CSV_PATH% }"

if [ ! -f "$CSV_PATH" ]; then
    echo ""
    echo "❌  File not found: $CSV_PATH"
    echo "    Try dragging the CSV directly onto this window."
    read -p "Press Enter to close..."
    exit 1
fi

echo ""
echo "┌─────────────────────────────────────────────"
echo "│  STEP 2 — Enter your niche keyword"
echo "│  Example: pet mental health"
echo "│           K-12 teacher tools"
echo "│           dog anxiety"
echo "└─────────────────────────────────────────────"
echo ""
read -p "  Seed keyword: " SEED

if [ -z "$SEED" ]; then
    echo "❌  No keyword entered."
    read -p "Press Enter to close..."
    exit 1
fi

echo ""
echo "⏳  Generating report..."
echo ""

python3 keyword_hunter.py --csv "$CSV_PATH" "$SEED"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ Done! Your report is in the reports/"
echo "     folder. Double-click the HTML file to"
echo "     open it in your browser."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Auto-open reports folder on Mac
open reports/ 2>/dev/null || true

read -p "Press Enter to close..."
