# UTGS — Upload To Gravity Sketch

Stuur een afbeelding naar je eigen server, en de server zet hem in je
Gravity Sketch-account op [app.gravitysketch.com](https://app.gravitysketch.com),
in My Files. Daar vind je hem daarna terug als Reference Image in VR.

```
curl -X POST http://jouw-server:8000/upload \
  -H "X-API-Key: jouw-sleutel" \
  -F "file=@portret.png"
```

Antwoord bij succes:

```json
{"status": "uploaded", "filename": "portret.png", "stored_as": "a1b2c3d4_portret.png", "gravity_sketch": "My Files op app.gravitysketch.com"}
```

## Waarom geen gewone API-aanroep?

Gravity Sketch heeft **geen openbare API**. De upload gebeurt daarom —
net als in het oudere project `vstencil` — via de webapp zelf, met
Playwright/Chromium. De bewezen klikvolgorde uit `vstencil`
(`python_scripts/upload_to_gravity_sketch.py`) is hier overgenomen:
knop `Upload files / folders` → `upload-files` → bestand kiezen →
wachten op `Upload complete`. Bestandsnamen langer dan 25 tekens worden
tijdelijk ingekort, omdat Gravity Sketch die niet accepteert.

## Installatie op je server

```bash
git clone https://github.com/gvdkooij/utgs.git
cd utgs
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env
```

## Eén keer inloggen

De API logt niet zelf in met een wachtwoord. Je logt één keer in, in
een browservenster, en die sessie wordt bewaard in `chrome-profile/`:

```bash
python3 login.py
```

Log in het venster in met je Gravity Sketch-account. Zodra de
uploadknop zichtbaar is, sluit het script af en is de sessie bewaard.

Op een server zonder scherm: draai `login.py` één keer met een scherm
(bijvoorbeeld via VNC, zoals in `vstencil`), of log eerst lokaal in en
kopieer de map `chrome-profile/` naar de server.

## Starten

```bash
chmod +x run.sh login-desktop.sh
./run.sh
# of als systemd-service: kopieer utgs.service naar /etc/systemd/system/
# en pas de gebruiker/map aan
```

De API luistert dan op poort 8000. Test met `GET /health`.

## Gebruik

Alleen JPG en PNG, max 20 MB (aanpasbaar met `UTGS_MAX_BYTES` in `.env`).

```bash
curl -X POST http://jouw-server:8000/upload -F "file=@foto.png"
```

Met een API-sleutel (aanrader zodra de server van buiten bereikbaar is):
zet `UTGS_API_KEY` in `.env` en stuur hem mee als `X-API-Key` header.
Zonder sleutel in `.env` is er geen sleutelcontrole.

## Veiligheid

`utgs` is een **openbare** repository. Zet dus nooit inloggegevens,
sleutels of de map `chrome-profile/` in Git:

- `.env`, `chrome-profile/` en `uploads/` staan in `.gitignore`.
- Je Gravity Sketch-wachtwoord staat nergens in deze code — alleen de
  browsersessie (cookies) in `chrome-profile/` op je eigen server.
- Deel de `X-API-Key` met niemand die geen bestanden mag uploaden.

## Bestanden

| Bestand | Wat het is |
| --- | --- |
| `app.py` | FastAPI-server: `POST /upload`, `GET /health` |
| `gravity_upload.py` | Upload naar Gravity Sketch via Playwright/Chromium |
| `login.py` | Eén keer inloggen, sessie bewaren |
| `login-desktop.sh` | Open Chromium met het UTGS-profiel (voor login via VNC-bureaublad) |
| `run.sh` | Start de API op poort 8000 |
| `utgs.service` | Voorbeeld systemd-service |
| `.env.example` | Voorbeeldinstellingen (kopieer naar `.env`) |
