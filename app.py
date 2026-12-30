"""UTGS — Upload To Gravity Sketch.

Kleine FastAPI-server: stuur een afbeelding (JPG/PNG) naar POST /upload
en de server zet hem in je Gravity Sketch-account op
app.gravitysketch.com, in My Files (Reference Images).

Gravity Sketch heeft geen openbare API, dus de upload gebeurt — net als
in vstencil — via de webapp zelf, met Playwright/Chromium en een
bewaard browserprofiel waarin je één keer bent ingelogd. Zie login.py
en README.md.
"""

import os
import shutil
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Header, HTTPException, UploadFile

from gravity_upload import upload_files

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

API_KEY = os.environ.get("UTGS_API_KEY", "").strip()
MAX_BYTES = int(os.environ.get("UTGS_MAX_BYTES", str(20 * 1024 * 1024)))
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

app = FastAPI(title="UTGS — Upload To Gravity Sketch")


def _check_api_key(x_api_key: str | None) -> None:
    """Als er een UTGS_API_KEY is ingesteld, is die verplicht."""
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Ongeldige of ontbrekende X-API-Key")


def _safe_filename(original: str) -> str:
    """Maak een veilige bestandsnaam, zonder mapdelen of rare tekens."""
    name = Path(original).name
    keep = "".join(c for c in name if c.isalnum() or c in ("-", "_", "."))
    return keep or "afbeelding.png"


@app.get("/")
async def root():
    return {
        "service": "utgs",
        "status": "ok",
        "upload": "POST /upload met een JPG- of PNG-bestand (form-field 'file')",
        "health": "GET /health",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(
    file: UploadFile = File(...),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    _check_api_key(x_api_key)

    if not file.filename:
        raise HTTPException(status_code=400, detail="Geen bestand meegestuurd")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Alleen JPG en PNG worden ondersteund, geen {ext or 'onbekend formaat'}",
        )

    safe_name = _safe_filename(file.filename)
    stored_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"
    stored_path = UPLOAD_DIR / stored_name

    size = 0
    with open(stored_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_BYTES:
                stored_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=413,
                    detail=f"Bestand te groot (max {MAX_BYTES // (1024 * 1024)} MB)",
                )
            buffer.write(chunk)

    try:
        await upload_files([stored_path])
    except Exception as exc:
        # Bestand blijft in uploads/ staan, zodat je het opnieuw kunt proberen
        raise HTTPException(
            status_code=502,
            detail=f"Upload naar Gravity Sketch mislukt: {exc}. "
            "Controleer of je nog bent ingelogd (zie login.py).",
        ) from exc

    return {
        "status": "uploaded",
        "filename": file.filename,
        "stored_as": stored_name,
        "gravity_sketch": "My Files op app.gravitysketch.com",
    }
