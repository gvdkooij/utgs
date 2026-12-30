"""Upload één of meer afbeeldingen naar Gravity Sketch Web.

Gebaseerd op de bewezen upload uit vstencil
(python_scripts/upload_to_gravity_sketch.py): Playwright/Chromium met een
blijvend browserprofiel. In dat profiel log je één keer in via login.py;
daarna hergebruikt elke upload die sessie, zonder dat er een wachtwoord
in code of in de repository staat.

Gravity Sketch heeft geen openbare API, dus dit klikt door de webapp:
knop 'Upload files / folders' -> 'upload-files' -> bestand kiezen ->
wachten op 'Upload complete'.
"""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright, expect

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
PROFILE_DIR = Path(os.environ.get("CHROME_PROFILE_DIR", str(BASE_DIR / "chrome-profile")))
GRAVITY_URL = "https://app.gravitysketch.com"
HEADLESS = os.environ.get("UTGS_HEADLESS", "true").lower() in ("1", "true", "yes")

# Gravity Sketch accepteert geen lange bestandsnamen bij upload.
MAX_FILENAME_LENGTH = 25


def _shorten_for_upload(path: Path) -> tuple[Path, Path | None]:
    """Kort een te lange bestandsnaam in. Geeft (te_uploaden_pad, origineel_pad_of_None)."""
    if len(path.name) <= MAX_FILENAME_LENGTH:
        return path, None

    room = MAX_FILENAME_LENGTH - len(path.suffix)
    new_name = path.stem[:room] + path.suffix
    new_path = path.with_name(new_name)
    counter = 1
    while new_path.exists():
        suffix = f"_{counter}"
        room = MAX_FILENAME_LENGTH - len(path.suffix) - len(suffix)
        new_path = path.with_name(path.stem[:room] + suffix + path.suffix)
        counter += 1

    path.rename(new_path)
    return new_path, path


async def _upload(files: list[Path]) -> list[Path]:
    for path in files:
        if not path.exists():
            raise FileNotFoundError(path)

    to_upload: list[Path] = []
    renamed: list[tuple[Path, Path]] = []
    for path in files:
        short, original = _shorten_for_upload(path)
        to_upload.append(short)
        if original is not None:
            renamed.append((short, original))
            print(f"Hernoemd voor upload: {original.name} -> {short.name}")

    try:
        async with async_playwright() as p:
            context = await p.chromium.launch_persistent_context(
                user_data_dir=str(PROFILE_DIR),
                headless=HEADLESS,
            )
            page = context.pages[0] if context.pages else await context.new_page()

            await page.goto(GRAVITY_URL, wait_until="networkidle")

            # Als we op een loginpagina belanden, is de sessie verlopen.
            body = (await page.content()).lower()
            if "sign in" in body and "upload files" not in body:
                await context.close()
                raise RuntimeError(
                    "Niet ingelogd op Gravity Sketch. "
                    "Draai eerst: python3 login.py"
                )

            menu_button = page.locator('[aria-label="Upload files / folders"]')
            await menu_button.wait_for(state="visible", timeout=60_000)
            await menu_button.click()
            await page.wait_for_timeout(500)

            upload_item = page.locator('[data-key="upload-files"]')
            await upload_item.wait_for(state="visible", timeout=60_000)

            async with page.expect_file_chooser() as fc_info:
                await upload_item.click()
            file_chooser = await fc_info.value
            await file_chooser.set_files([str(b) for b in to_upload])

            await expect(page.get_by_text("Upload complete")).to_be_visible(timeout=60_000)
            print(f"{len(to_upload)} bestand(en) succesvol geüpload naar Gravity Sketch")
            await context.close()
    finally:
        for temporary, original in renamed:
            if temporary.exists():
                temporary.rename(original)

    return files


def upload_files_sync(files: list[Path]) -> list[Path]:
    return asyncio.run(_upload(files))


async def upload_files(files: list[Path]) -> list[Path]:
    return await _upload(files)


if __name__ == "__main__":
    import sys

    targets = [Path(a) for a in sys.argv[1:]] or [BASE_DIR / "uploads" / "test.png"]
    upload_files_sync(targets)
