"""Eén keer inloggen op Gravity Sketch, zodat de API daarna geen
wachtwoord meer nodig heeft.

Gebruik:
    python3 login.py

Dit opent Chromium met het blijvende profiel uit CHROME_PROFILE_DIR
(standaard ./chrome-profile) op app.gravitysketch.com. Log daar zelf in
met je Gravity Sketch-account, in het browservenster. De login is
e-mail eerst: vul je e-mailadres in, klik op "Continue" en vul daarna
je wachtwoord in. De loginpagina is beveiligd met reCAPTCHA, dus
automatisch inloggen met een wachtwoord in een script werkt vaak niet —
vandaar deze handmatige login, één keer. Zodra de
uploadknop zichtbaar is, is de sessie bewaard en sluit het script af.

Er wordt geen wachtwoord opgeslagen in een bestand, in code of in de
repository — alleen de browsersessie (cookies) in chrome-profile, en
die map staat in .gitignore en hoort nooit in Git.
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROFILE_DIR = Path(os.environ.get("CHROME_PROFILE_DIR", str(BASE_DIR / "chrome-profile")))
GRAVITY_URL = "https://app.gravitysketch.com"


async def main() -> int:
    print("Open Gravity Sketch om in te loggen...")
    print(f"Profielmap: {PROFILE_DIR}")
    print("Log in het browservenster in met je Gravity Sketch-account.")
    print("Het script sluit vanzelf zodra je bent ingelogd (max 10 minuten wachten).")

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
        )
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(GRAVITY_URL, wait_until="networkidle")

        try:
            await page.locator('[aria-label="Upload files / folders"]').wait_for(
                state="visible", timeout=600_000
            )
        except Exception:
            print("Niet ingelogd binnen 10 minuten. Probeer het opnieuw met: python3 login.py")
            await context.close()
            return 1

        print("Ingelogd! De sessie is bewaard in het browserprofiel.")
        print("Je kunt de API nu starten met: ./run.sh  (of: uvicorn app:app --host 0.0.0.0 --port 8000)")
        await context.close()
        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
