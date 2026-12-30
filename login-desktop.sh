#!/bin/bash
# Open Chromium op Gravity Sketch met het UTGS-browserprofiel,
# voor de eenmalige login (bijvoorbeeld vanaf het VNC-bureaublad).
# De sessie wordt bewaard in chrome-profile/ en daarna door de API hergebruikt.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
CHROME=$("$DIR/.venv/bin/python" -c "from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    print(p.chromium.executable_path)")
exec "$CHROME" --no-sandbox --user-data-dir="$DIR/chrome-profile" --disable-gpu --no-first-run https://app.gravitysketch.com
