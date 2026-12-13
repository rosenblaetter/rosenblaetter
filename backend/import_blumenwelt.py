import json
import shutil
from pathlib import Path
from decimal import Decimal
from datetime import datetime

from database import SessionLocal
from models import Produkt

BASE_DIR = Path(__file__).resolve().parent
IMPORT_DIR = Path.home() / "blumenwelt_import"
IMAGE_SOURCE = IMPORT_DIR / "uploads"
UPLOAD_DIR = BASE_DIR / "uploads"
JSON_FILE = IMPORT_DIR / "produkte.json"

with open(JSON_FILE, encoding="utf-8") as f:
    produkte = json.load(f)

if len(produkte) != 12:
    raise RuntimeError(f"Erwartet: 12 Produkte. Gefunden: {len(produkte)}")

for p in produkte:
    dateiname = Path(p["bild_url"]).name
    if not (IMAGE_SOURCE / dateiname).is_file():
        raise FileNotFoundError(f"Bild fehlt: {dateiname}")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

neue_produkte = []

for p in produkte:
    dateiname = Path(p["bild_url"]).name

    shutil.copy2(IMAGE_SOURCE / dateiname, UPLOAD_DIR / dateiname)

    neue_produkte.append(
        Produkt(
            id=p["id"],
            name=p["name"],
            kategorie=p["kategorie"],
            beschreibung=p["beschreibung"],
            preis=Decimal(str(p["preis"])),
            bild_url=f"/blumenwelt-api/uploads/{dateiname}",
            aktiv=bool(p["aktiv"]),
            lagerbestand=p["lagerbestand"],
            erstellt_am=datetime.fromisoformat(p["erstellt_am"])
        )
    )

with SessionLocal() as db:
    with db.begin():
        db.query(Produkt).delete(synchronize_session=False)
        db.add_all(neue_produkte)

print("IMPORT ERFOLGREICH!")
print("Produkte übernommen:", len(neue_produkte))
print("Bilder kopiert:", len(neue_produkte))

