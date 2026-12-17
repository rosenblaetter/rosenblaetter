
import os
import html
import secrets
import bcrypt
import base64
import json
import urllib.error
import urllib.parse
import urllib.request

from io import BytesIO
from uuid import uuid4
from PIL import Image, UnidentifiedImageError

from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from jose import JWTError, jwt

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Request
)
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

from sqlalchemy.orm import Session
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError

from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

from database import get_db, engine, Base
from models import Produkt, Bestellung, Bestellposition, Kunde

# ========================================
# GEHEIME EINSTELLUNGEN
# ========================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Separater Kundenkonto-Router; die Admin-Authentifizierung bleibt unverändert.
from kundenkonto_router import (
    router as kundenkonto_router,
    kunden_oauth2,
    optionaler_kunde_id,
)

# ========================================
# PAYPAL KONFIGURATION
# ========================================

PAYPAL_MODE = os.getenv("PAYPAL_MODE", "sandbox")

if PAYPAL_MODE == "sandbox":
    PAYPAL_API_BASE = "https://api-m.sandbox.paypal.com"
else:
    PAYPAL_API_BASE = "https://api-m.paypal.com"

PAYPAL_CLIENT_ID = os.getenv("PAYPAL_CLIENT_ID")
PAYPAL_CLIENT_SECRET = os.getenv("PAYPAL_CLIENT_SECRET")
PAYPAL_WEBHOOK_ID = os.getenv("PAYPAL_WEBHOOK_ID")

# ========================================
# BREVO – KAUFBESTÄTIGUNG PER E-MAIL
# ========================================

BREVO_API_KEY = os.getenv("BREVO_API_KEY")

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"

BREVO_ABSENDER_NAME = "ROSEN & BLÄTTER"
BREVO_ABSENDER_EMAIL = "mani8klein1@gmail.com"
BESTELLBENACHRICHTIGUNG_EMAIL = os.getenv(
    "BESTELLBENACHRICHTIGUNG_EMAIL"
)

# ========================================
# BREVO – KAUFBESTÄTIGUNG VERSENDEN
# ========================================

def kaufbestaetigung_versenden(bestellung, db):

    if not BREVO_API_KEY:
        print("Brevo-Fehler: API-Schlüssel fehlt.")
        return "fehlgeschlagen"

    try:
        # Versand nur einmal gleichzeitig beanspruchen.
        ergebnis = db.execute(
            update(Bestellung)
            .where(
                Bestellung.id == bestellung.id,
                Bestellung.zahlungsstatus == "bezahlt",
                Bestellung.email_status.in_([
                    "nicht_versendet",
                    "fehlgeschlagen"
                ])
            )
            .values(
                email_status="wird_versendet",
                email_fehler=None
            )
        )

        db.commit()

        if ergebnis.rowcount != 1:
            db.refresh(bestellung)
            return bestellung.email_status

        db.refresh(bestellung)

        # Bestellpositionen für die E-Mail vorbereiten.
        artikel_html = ""

        for position in bestellung.positionen:
            einzelpreis = Decimal(str(position.einzelpreis))
            zeilensumme = einzelpreis * position.menge

            artikel_html += f"""
            <tr>
                <td>{position.produktname}</td>
                <td>{position.menge}</td>
                <td>{einzelpreis:.2f} €</td>
                <td>{zeilensumme:.2f} €</td>
            </tr>
            """

        lieferhinweis = (
            bestellung.lieferhinweis or "Kein Lieferhinweis"
        )

        betrag = Decimal(str(bestellung.gesamtbetrag))

        html_inhalt = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #333;">
            <div style="max-width: 650px; margin: auto;">

                <h1 style="color: #1A4D46;">
                    ROSEN &amp; BLÄTTER
                </h1>

                <h2>Vielen Dank für deine Bestellung!</h2>

                <p>Hallo {bestellung.kundenname},</p>

                <p>
                    deine Zahlung über PayPal war erfolgreich.
                    Wir haben deine Bestellung erhalten.
                </p>

                <p>
                    <strong>Bestellnummer:</strong>
                    {bestellung.bestellnummer}
                </p>

                <p>
                    <strong>Zahlungsstatus:</strong> Bezahlt
                </p>

                <h3>Deine Bestellung</h3>

                <table style="width: 100%; border-collapse: collapse;">
                    <thead>
                        <tr style="background: #f0f0f0;">
                            <th>Artikel</th>
                            <th>Menge</th>
                            <th>Einzelpreis</th>
                            <th>Gesamt</th>
                        </tr>
                    </thead>
                    <tbody>
                        {artikel_html}
                    </tbody>
                </table>

                <h3>Gesamtbetrag: {betrag:.2f} €</h3>

                <h3>Lieferadresse</h3>

                <p>
                    {bestellung.kundenname}<br>
                    {bestellung.strasse}<br>
                    {bestellung.plz} {bestellung.stadt}
                </p>

                <p>
                    <strong>Lieferhinweis:</strong><br>
                    {lieferhinweis}
                </p>

                <hr>

                <p>
                    Vielen Dank für dein Vertrauen!
                </p>

                <p>
                    Dein Team von ROSEN &amp; BLÄTTER
                </p>

            </div>
        </body>
        </html>
        """

        daten = {
            "sender": {
                "name": BREVO_ABSENDER_NAME,
                "email": BREVO_ABSENDER_EMAIL
            },
            "to": [
                {
                    "email": bestellung.email,
                    "name": bestellung.kundenname
                }
            ],
            "subject": (
                f"Bestellbestätigung {bestellung.bestellnummer} "
                "- ROSEN & BLÄTTER"
            ),
            "htmlContent": html_inhalt
        }

        anfrage = urllib.request.Request(
            BREVO_API_URL,
            data=json.dumps(daten).encode("utf-8"),
            headers={
                "api-key": BREVO_API_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(anfrage, timeout=20) as antwort:
            if antwort.status not in (200, 201, 202):
                raise RuntimeError(
                    f"Unerwarteter Brevo-Status: {antwort.status}"
                )

        # Erfolgreichen Versand speichern.
        bestellung.email_status = "gesendet"
        bestellung.email_gesendet_am = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)
        bestellung.email_fehler = None

        db.commit()

        print(
            "Brevo: Kaufbestätigung versendet:",
            bestellung.bestellnummer
        )

        return "gesendet"

    except Exception as fehler:

        db.rollback()

        fehlertext = str(fehler)[:2000]

        print(
            "Brevo: E-Mail-Versand fehlgeschlagen:",
            fehlertext
        )

        try:
            db.execute(
                update(Bestellung)
                .where(Bestellung.id == bestellung.id)
                .values(
                    email_status="fehlgeschlagen",
                    email_fehler=fehlertext
                )
            )
            db.commit()

        except Exception:
            db.rollback()

        return "fehlgeschlagen"



# ========================================
# BREVO – BESTELLBENACHRICHTIGUNG AN INHABER
# ========================================

def inhaber_benachrichtigung_versenden(bestellung, db):

    if not BREVO_API_KEY:
        print("Brevo-Fehler: API-Schlüssel fehlt.")
        return "fehlgeschlagen"

    if not BESTELLBENACHRICHTIGUNG_EMAIL:
        print("Brevo-Fehler: Empfängeradresse des Inhabers fehlt.")
        return "fehlgeschlagen"

    try:
        # Versand für diese Bestellung exklusiv beanspruchen.
        ergebnis = db.execute(
            update(Bestellung)
            .where(
                Bestellung.id == bestellung.id,
                Bestellung.zahlungsstatus == "bezahlt",
                Bestellung.inhaber_email_status.in_([
                    "nicht_versendet",
                    "fehlgeschlagen"
                ])
            )
            .values(
                inhaber_email_status="wird_versendet",
                inhaber_email_fehler=None
            )
        )

        db.commit()

        # Wenn bereits versendet oder gerade verarbeitet:
        if ergebnis.rowcount != 1:
            db.refresh(bestellung)
            return bestellung.inhaber_email_status

        db.refresh(bestellung)

        # Bestellpositionen vorbereiten.
        artikel_html = ""

        for position in bestellung.positionen:

            einzelpreis = Decimal(str(position.einzelpreis))
            zeilensumme = einzelpreis * position.menge

            artikel_html += f"""
            <tr>
                <td>{html.escape(position.produktname)}</td>
                <td>{position.menge}</td>
                <td>{einzelpreis:.2f} €</td>
                <td>{zeilensumme:.2f} €</td>
            </tr>
            """

        betrag = Decimal(str(bestellung.gesamtbetrag))

        kundenname = html.escape(bestellung.kundenname)
        email = html.escape(bestellung.email)
        telefon = html.escape(bestellung.telefon)
        strasse = html.escape(bestellung.strasse)
        plz = html.escape(bestellung.plz)
        stadt = html.escape(bestellung.stadt)

        lieferhinweis = html.escape(
            bestellung.lieferhinweis or "Kein Lieferhinweis"
        ).replace("\n", "<br>")

        # E-Mail für den Ladeninhaber.
        html_inhalt = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #333;">

            <div style="max-width: 700px; margin: auto;">

                <h1 style="color: #1A4D46;">
                    ROSEN &amp; BLÄTTER
                </h1>

                <h2>Neue Bestellung eingegangen!</h2>

                <p>
                    Eine neue Bestellung wurde erfolgreich bezahlt.
                </p>

                <p>
                    <strong>Bestellnummer:</strong>
                    {html.escape(bestellung.bestellnummer)}
                </p>

                <p>
                    <strong>Zahlungsstatus:</strong>
                    <span style="color: green;">Bezahlt</span>
                </p>

                <hr>

                <h3>Kundendaten</h3>

                <p>
                    <strong>Name:</strong> {kundenname}<br>
                    <strong>E-Mail:</strong> {email}<br>
                    <strong>Telefon:</strong> {telefon}
                </p>

                <h3>Lieferadresse</h3>

                <p>
                    {kundenname}<br>
                    {strasse}<br>
                    {plz} {stadt}
                </p>

                <p>
                    <strong>Lieferhinweis:</strong><br>
                    {lieferhinweis}
                </p>

                <h3>Bestellte Artikel</h3>

                <table style="
                    width: 100%;
                    border-collapse: collapse;
                    text-align: left;
                ">
                    <thead>
                        <tr style="background: #f0f0f0;">
                            <th>Artikel</th>
                            <th>Menge</th>
                            <th>Einzelpreis</th>
                            <th>Gesamt</th>
                        </tr>
                    </thead>

                    <tbody>
                        {artikel_html}
                    </tbody>
                </table>

                <h2 style="color: #1A4D46;">
                    Gesamtbetrag: {betrag:.2f} €
                </h2>

                <hr>

                <p>
                    Diese Bestellung kann jetzt im Admin-Dashboard
                    bearbeitet werden.
                </p>

                <p>
                    ROSEN &amp; BLÄTTER – Automatische Bestellbenachrichtigung
                </p>

            </div>

        </body>
        </html>
        """

        daten = {
            "sender": {
                "name": BREVO_ABSENDER_NAME,
                "email": BREVO_ABSENDER_EMAIL
            },
            "to": [
                {
                    "email": BESTELLBENACHRICHTIGUNG_EMAIL
                }
            ],
            "subject": (
                f"Neue bezahlte Bestellung "
                f"{bestellung.bestellnummer} – ROSEN & BLÄTTER"
            ),
            "htmlContent": html_inhalt
        }

        anfrage = urllib.request.Request(
            BREVO_API_URL,
            data=json.dumps(daten).encode("utf-8"),
            headers={
                "api-key": BREVO_API_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(anfrage, timeout=20) as antwort:

            if antwort.status not in (200, 201, 202):
                raise RuntimeError(
                    f"Unerwarteter Brevo-Status: {antwort.status}"
                )

        # Erfolgreichen Versand speichern.
        bestellung.inhaber_email_status = "gesendet"

        bestellung.inhaber_email_gesendet_am = datetime.now(
            timezone.utc
        ).replace(tzinfo=None)

        bestellung.inhaber_email_fehler = None

        db.commit()

        print(
            "Brevo: Inhaber-Benachrichtigung versendet:",
            bestellung.bestellnummer
        )

        return "gesendet"

    except Exception as fehler:

        db.rollback()

        fehlertext = str(fehler)[:2000]

        print(
            "Brevo: Inhaber-Benachrichtigung fehlgeschlagen:",
            fehlertext
        )

        try:
            db.execute(
                update(Bestellung)
                .where(Bestellung.id == bestellung.id)
                .values(
                    inhaber_email_status="fehlgeschlagen",
                    inhaber_email_fehler=fehlertext
                )
            )

            db.commit()

        except Exception as speicherfehler:
            db.rollback()
            print(
                "Fehler beim Speichern des Inhaber-E-Mail-Status:",
                str(speicherfehler)[:500]
            )

        return "fehlgeschlagen"




# ========================================
# PAYPAL – ZUGRIFFSTOKEN
# ========================================

def paypal_zugriffstoken():

    if not PAYPAL_CLIENT_ID or not PAYPAL_CLIENT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="PayPal-Zugangsdaten fehlen."
        )

    zugangsdaten = f"{PAYPAL_CLIENT_ID}:{PAYPAL_CLIENT_SECRET}"
    kodiert = base64.b64encode(
        zugangsdaten.encode("utf-8")
    ).decode("utf-8")

    url = f"{PAYPAL_API_BASE}/v1/oauth2/token"

    daten = urllib.parse.urlencode({
        "grant_type": "client_credentials"
    }).encode("utf-8")

    anfrage = urllib.request.Request(
        url,
        data=daten,
        headers={
            "Authorization": f"Basic {kodiert}",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(anfrage, timeout=20) as antwort:
            ergebnis = json.loads(antwort.read().decode("utf-8"))

        token = ergebnis.get("access_token")

        if not token:
            raise HTTPException(
                status_code=502,
                detail="PayPal hat kein Zugriffstoken geliefert."
            )

        return token

    except urllib.error.HTTPError as fehler:
        raise HTTPException(
            status_code=502,
            detail=f"PayPal-Anmeldung fehlgeschlagen (HTTP {fehler.code})."
        )

    except urllib.error.URLError:
        raise HTTPException(
            status_code=502,
            detail="PayPal ist momentan nicht erreichbar."
        )



# ========================================
# PAYPAL – API-ANFRAGEN
# ========================================

def paypal_api_anfrage(methode, pfad, daten=None, request_id=None):

    token = paypal_zugriffstoken()

    url = f"{PAYPAL_API_BASE}{pfad}"

    header = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    if request_id:
        header["PayPal-Request-Id"] = request_id

    inhalt = None

    if daten is not None:
        inhalt = json.dumps(daten).encode("utf-8")

    anfrage = urllib.request.Request(
        url,
        data=inhalt,
        headers=header,
        method=methode
    )

    try:
        with urllib.request.urlopen(anfrage, timeout=30) as antwort:
            return json.loads(
                antwort.read().decode("utf-8")
            )

    except urllib.error.HTTPError as fehler:
        raise HTTPException(
            status_code=502,
            detail=f"PayPal-Fehler (HTTP {fehler.code})."
        )

    except urllib.error.URLError:
        raise HTTPException(
            status_code=502,
            detail="PayPal ist momentan nicht erreichbar."
        )

    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=502,
            detail="PayPal hat eine ungültige Antwort geliefert."
        )



# ========================================
# PAYPAL – ZAHLUNG ERSTELLEN
# ========================================

PAYPAL_RETURN_URL = os.getenv(
    "PAYPAL_RETURN_URL",
    "http://127.0.0.1:5500/checkout.html?paypal=success"
)

PAYPAL_CANCEL_URL = os.getenv(
    "PAYPAL_CANCEL_URL",
    "http://127.0.0.1:5500/checkout.html?paypal=cancel"
)


def paypal_bestellung_erstellen(bestellung):

    betrag = Decimal(str(bestellung.gesamtbetrag))

    daten = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": bestellung.bestellnummer,
                "invoice_id": bestellung.bestellnummer,
                "custom_id": bestellung.bestellnummer,
                "amount": {
                    "currency_code": "EUR",
                    "value": f"{betrag:.2f}"
                }
            }
        ],
        "payment_source": {
            "paypal": {
                "experience_context": {
                    "brand_name": "Blumenwelt",
                    "locale": "de-DE",
                    "user_action": "PAY_NOW",
                    "return_url": PAYPAL_RETURN_URL,
                    "cancel_url": PAYPAL_CANCEL_URL
                }
            }
        }
    }

    ergebnis = paypal_api_anfrage(
        "POST",
        "/v2/checkout/orders",
        daten=daten,
        request_id=f"BW-{bestellung.bestellnummer}"
    )

    paypal_id = ergebnis.get("id")

    freigabe_url = next(
        (
            link["href"]
            for link in ergebnis.get("links", [])
            if link.get("rel") in ("approve", "payer-action")
        ),
        None
    )

    if not paypal_id or not freigabe_url:
        raise HTTPException(
            status_code=502,
            detail="PayPal hat keine gültige Zahlungsfreigabe geliefert."
        )

    return {
        "paypal_order_id": paypal_id,
        "freigabe_url": freigabe_url
    }



# ========================================
# DATENBANKTABELLEN ERSTELLEN
# ========================================

Base.metadata.create_all(bind=engine)


# ======================================================


ADMIN_USERNAME = os.getenv("ADMIN_USERNAME")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH")
SECRET_KEY = os.getenv("SECRET_KEY")

if not ADMIN_USERNAME or not ADMIN_PASSWORD_HASH or not SECRET_KEY:
    raise RuntimeError("Die geheimen Admin-Einstellungen fehlen!")

ALGORITHM = "HS256"
TOKEN_GUELTIGKEIT_STUNDEN = 8

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="login",
    scheme_name="BLUMENWELT Admin",
    auto_error=True
)


# ========================================
# FASTAPI
# ========================================


app = FastAPI(
    title="BLUMENWELT API",
    description="Backend für den Blumenladen in Duisburg",
    version="1.0.0"
)

app.include_router(kundenkonto_router)



# ========================================
# BILDERORDNER
# ========================================

UPLOAD_DIR = BASE_DIR / "uploads"

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)

app.mount(
    "/uploads",
    StaticFiles(directory=UPLOAD_DIR),
    name="uploads"
)



app.add_middleware(
    CORSMiddleware,
    allow_origins=[
       # "https://blumenwelt-du.github.io",
        "https://rosenblaetter.github.io",
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========================================
# STARTSEITE UND GESUNDHEITSCHECK
# ========================================

@app.get("/")
def startseite():
    return {
        "projekt": "BLUMENWELT",
        "status": "Backend läuft"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "nachricht": "BLUMENWELT API ist erreichbar"
    }


# ========================================
# ADMIN-ANMELDUNG
# ========================================

@app.post("/login")
def admin_login(
    form_data: OAuth2PasswordRequestForm = Depends()
):
    try:
        passwort_ok = bcrypt.checkpw(
            form_data.password.encode("utf-8"),
            ADMIN_PASSWORD_HASH.encode("utf-8")
        )
    except (ValueError, TypeError):
        passwort_ok = False

    benutzer_ok = secrets.compare_digest(
        form_data.username,
        ADMIN_USERNAME
    )

    if not (benutzer_ok and passwort_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Benutzername oder Passwort falsch",
            headers={"WWW-Authenticate": "Bearer"}
        )

    ablaufzeit = datetime.now(timezone.utc) + timedelta(
        hours=TOKEN_GUELTIGKEIT_STUNDEN
    )

    token = jwt.encode(
        {
            "sub": ADMIN_USERNAME,
            "exp": ablaufzeit
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_GUELTIGKEIT_STUNDEN * 3600
    }


# ========================================
# ADMIN-ZUGRIFF PRÜFEN
# ========================================

def admin_pruefen(token: str = Depends(oauth2_scheme)):

    fehler = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Anmeldung erforderlich oder Zugang abgelaufen",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        benutzername = payload.get("sub")

        if not benutzername:
            raise fehler

        if not secrets.compare_digest(
            benutzername,
            ADMIN_USERNAME
        ):
            raise fehler

        return benutzername

    except JWTError:
        raise fehler


# ========================================
# GESCHÜTZTER ADMIN-TEST
# ========================================

@app.get("/admin/status")
def admin_status(
    admin: str = Depends(admin_pruefen)
):
    return {
        "angemeldet": True,
        "bereich": "BLUMENWELT Administration"
    }


# ========================================
# PRODUKTDATEN PRÜFEN
# ========================================

class ProduktErstellen(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    name: str = Field(min_length=2, max_length=200)

    kategorie: str = Field(min_length=2, max_length=100)

    beschreibung: str | None = Field(
        default=None,
        max_length=5000
    )

    preis: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    bild_url: str | None = Field(
        default=None,
        max_length=500
    )

    aktiv: bool = True

    lagerbestand: int = Field(
        default=0,
        ge=0
    )



# ========================================
# BESTELLUNG: EINGABEDATEN PRÜFEN
# ========================================

class BestellpositionAnfrage(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    produkt_id: int = Field(gt=0)
    menge: int = Field(gt=0, le=50)


class BestellungErstellen(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    kundenname: str = Field(min_length=3, max_length=200)

    email: str = Field(
        min_length=5,
        max_length=200,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    telefon: str = Field(min_length=7, max_length=50)

    strasse: str = Field(min_length=3, max_length=200)

    plz: str = Field(pattern=r"^[0-9]{5}$")

    stadt: str = Field(min_length=2, max_length=100)

    lieferhinweis: str | None = Field(
        default=None,
        max_length=2000
    )

    positionen: list[BestellpositionAnfrage] = Field(
        min_length=1,
        max_length=50
    )



# ========================================
# BESTELLSTATUS ÄNDERN
# ========================================

class BestellstatusAendern(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    bestellstatus: Literal[
        "neu",
        "in_bearbeitung",
        "geliefert",
        "storniert"
    ]



# ========================================
# PRODUKTE ANZEIGEN
# ========================================

@app.get("/produkte")
def produkte_anzeigen(
    db: Session = Depends(get_db)
):
    produkte = (
        db.query(Produkt)
        .filter(Produkt.aktiv == True)
        .order_by(Produkt.id.desc())
        .all()
    )

    return [
        {
            "id": produkt.id,
            "name": produkt.name,
            "kategorie": produkt.kategorie,
            "beschreibung": produkt.beschreibung,
            "preis": float(produkt.preis),
            "bild_url": produkt.bild_url,
            "aktiv": produkt.aktiv,
            "lagerbestand": produkt.lagerbestand
        }
        for produkt in produkte
    ]



# ========================================
# ADMIN: ALLE PRODUKTE ANZEIGEN
# ========================================

@app.get("/admin/produkte")
def admin_alle_produkte(
    db: Session = Depends(get_db),
    admin: str = Depends(admin_pruefen)
):
    produkte = (
        db.query(Produkt)
        .order_by(Produkt.id.desc())
        .all()
    )

    return [
        {
            "id": produkt.id,
            "name": produkt.name,
            "kategorie": produkt.kategorie,
            "beschreibung": produkt.beschreibung,
            "preis": float(produkt.preis),
            "bild_url": produkt.bild_url,
            "aktiv": produkt.aktiv,
            "lagerbestand": produkt.lagerbestand
        }
        for produkt in produkte
    ]





# ========================================
# NEUES PRODUKT ANLEGEN
# ========================================

@app.post("/produkte", status_code=201)
def produkt_hinzufuegen(
    daten: ProduktErstellen,
    admin: str = Depends(admin_pruefen),
    db: Session = Depends(get_db)
):

    neues_produkt = Produkt(
        name=daten.name,
        kategorie=daten.kategorie,
        beschreibung=daten.beschreibung,
        preis=daten.preis,
        bild_url=daten.bild_url,
        aktiv=daten.aktiv,
        lagerbestand=daten.lagerbestand
    )

    try:
        db.add(neues_produkt)
        db.commit()
        db.refresh(neues_produkt)

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
     
       status_code=500,
            detail="Produkt konnte nicht gespeichert werden."
        )

    return {
        "nachricht": "Produkt erfolgreich angelegt",
        "produkt": {
            "id": neues_produkt.id,
            "name": neues_produkt.name,
            "kategorie": neues_produkt.kategorie,
            "beschreibung": neues_produkt.beschreibung,
            "preis": float(neues_produkt.preis),
            "bild_url": neues_produkt.bild_url,
            "aktiv": neues_produkt.aktiv,
            "lagerbestand": neues_produkt.lagerbestand
        }
    }



# ========================================
# PRODUKT BEARBEITEN
# ========================================


@app.put("/produkte/{produkt_id}")
def produkt_bearbeiten(
    produkt_id: int,
    daten: ProduktErstellen,
    admin: str = Depends(admin_pruefen),
    db: Session = Depends(get_db)
):

    produkt = db.query(Produkt).filter(
        Produkt.id == produkt_id
    ).first()

    if not produkt:
        raise HTTPException(
            status_code=404,
            detail="Produkt nicht gefunden"
        )

    # Altes Bild vor der Änderung sichern
    altes_bild = produkt.bild_url

    # Produktdaten aktualisieren
    produkt.name = daten.name
    produkt.kategorie = daten.kategorie
    produkt.beschreibung = daten.beschreibung
    produkt.preis = daten.preis
    produkt.bild_url = daten.bild_url
    produkt.aktiv = daten.aktiv
    produkt.lagerbestand = daten.lagerbestand

    try:
        db.commit()
        db.refresh(produkt)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Produkt konnte nicht aktualisiert werden."
        )

    # Altes Bild nur löschen, wenn ein anderes Bild gespeichert wurde
    if altes_bild and altes_bild != produkt.bild_url:

        # Keine externen Bilder löschen
        if not altes_bild.startswith("http"):

            dateiname = Path(altes_bild).name
            dateipfad = UPLOAD_DIR / dateiname

            # Prüfen, ob ein anderes Produkt dasselbe Bild verwendet
            anderes_produkt = db.query(Produkt).filter(
                Produkt.bild_url == altes_bild
            ).first()

            if not anderes_produkt:
                try:
                    dateipfad.unlink(missing_ok=True)
                except OSError as fehler:
                    print(
                        f"Altes Bild konnte nicht gelöscht werden: {fehler}"
                    )

    return {
        "nachricht": "Produkt erfolgreich aktualisiert",
        "produkt": {
            "id": produkt.id,
            "name": produkt.name,
            "kategorie": produkt.kategorie,
            "beschreibung": produkt.beschreibung,
            "preis": float(produkt.preis),
            "bild_url": produkt.bild_url,
            "aktiv": produkt.aktiv,
            "lagerbestand": produkt.lagerbestand
        }
    }




# ========================================
# PRODUKT AKTIVIEREN / DEAKTIVIEREN
# ========================================

@app.patch("/produkte/{produkt_id}/status")
def produkt_status_aendern(
    produkt_id: int,
    aktiv: bool,
    admin: str = Depends(admin_pruefen),
    db: Session = Depends(get_db)
):

    produkt = db.query(Produkt).filter(
        Produkt.id == produkt_id
    ).first()

    if not produkt:
        raise HTTPException(
            status_code=404,
            detail="Produkt nicht gefunden"
        )

    produkt.aktiv = aktiv

    try:
        db.commit()
        db.refresh(produkt)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Produktstatus konnte nicht geändert werden."
        )

    return {
        "nachricht": "Produktstatus erfolgreich geändert",
        "produkt": {
            "id": produkt.id,
            "name": produkt.name,
            "aktiv": produkt.aktiv
        }
    }




# ========================================
# PRODUKT ENDGÜLTIG LÖSCHEN
# ========================================

@app.delete("/produkte/{produkt_id}")
def produkt_loeschen(
    produkt_id: int,
    admin: str = Depends(admin_pruefen),
    db: Session = Depends(get_db)
):

    produkt = db.query(Produkt).filter(
        Produkt.id == produkt_id
    ).first()

    if not produkt:
        raise HTTPException(
            status_code=404,
            detail="Produkt nicht gefunden"
        )

    # Bildadresse vor dem Löschen sichern
    bild_url = produkt.bild_url

    try:
        db.delete(produkt)
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Produkt konnte nicht gelöscht werden."
        )

    # Zugehörige lokale Bilddatei löschen
    if bild_url and not bild_url.startswith("http"):

        dateiname = Path(bild_url).name
        dateipfad = UPLOAD_DIR / dateiname

        try:
            dateipfad.unlink(missing_ok=True)

        except OSError as fehler:
            print(f"Bilddatei konnte nicht gelöscht werden: {fehler}")

    return {
        "nachricht": "Produkt und Bild erfolgreich gelöscht",
        "produkt_id": produkt_id
    }




# ========================================
# PRODUKTFOTO HOCHLADEN
# ========================================

@app.post("/upload")
async def bild_hochladen(
    datei: UploadFile = File(...),
    admin: str = Depends(admin_pruefen)
):

    MAX_GROESSE = 5 * 1024 * 1024

    ERLAUBTE_FORMATE = {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp"
    }

    inhalt = await datei.read(MAX_GROESSE + 1)

    if not inhalt:
        raise HTTPException(
            status_code=400,
            detail="Die Datei ist leer."
        )

    if len(inhalt) > MAX_GROESSE:
        raise HTTPException(
            status_code=413,
            detail="Das Bild darf maximal 5 MB groß sein."
        )

    try:
        with Image.open(BytesIO(inhalt)) as bild:
            bild_format = bild.format

            if bild_format not in ERLAUBTE_FORMATE:
                raise HTTPException(
                    status_code=400,
                    detail="Nur JPEG, PNG und WebP sind erlaubt."
                )

            if bild.width > 6000 or bild.height > 6000:
                raise HTTPException(
                    status_code=400,
                    detail="Das Bild ist zu groß aufgelöst."
                )

            bild.verify()

    except HTTPException:
        raise

    except (UnidentifiedImageError, OSError):
        raise HTTPException(
            status_code=400,
            detail="Die hochgeladene Datei ist kein gültiges Bild."
        )

    dateiname = f"{uuid4().hex}{ERLAUBTE_FORMATE[bild_format]}"

    dateipfad = UPLOAD_DIR / dateiname

    dateipfad.write_bytes(inhalt)

    return {
        "nachricht": "Bild erfolgreich hochgeladen",
        "dateiname": dateiname,
        "bild_url": f"/uploads/{dateiname}"
    }


# ========================================
# BESTELLUNG ERSTELLEN
# ========================================

@app.post("/bestellungen", status_code=201)
def bestellung_erstellen(
    daten: BestellungErstellen,
    db: Session = Depends(get_db),
    token: str | None = Depends(kunden_oauth2),
):

    try:
        # Doppelte Produkt-IDs zusammenfassen
        warenkorb = {}

        for position in daten.positionen:
            warenkorb[position.produkt_id] = (
                warenkorb.get(position.produkt_id, 0)
                + position.menge
            )

        # Produkte direkt aus der Datenbank laden
        produkte = (
            db.query(Produkt)
            .filter(
                Produkt.id.in_(warenkorb.keys()),
                Produkt.aktiv == True
            )
            .all()
        )

        if len(produkte) != len(warenkorb):
            raise HTTPException(
                status_code=400,
                detail="Ein Produkt ist nicht mehr verfügbar."
            )

        gesamtbetrag = Decimal("0.00")
        positionen = []

        for produkt in produkte:
            menge = warenkorb[produkt.id]

            if produkt.lagerbestand < menge:
                raise HTTPException(
                    status_code=400,
                    detail=f"Nicht genügend Bestand für: {produkt.name}"
                )

            einzelpreis = Decimal(str(produkt.preis))
            gesamtbetrag += einzelpreis * menge

            positionen.append(
                Bestellposition(
                    produkt_id=produkt.id,
                    produktname=produkt.name,
                    einzelpreis=einzelpreis,
                    menge=menge
                )
            )

        # Kundenkonto ist optional. Ohne gültigen Token bleibt es eine Gastbestellung.
        kunde_id = optionaler_kunde_id(token, db)

        # Neue Bestellung anlegen
        neue_bestellung = Bestellung(
            kunde_id=kunde_id,
            bestellnummer=f"BW-{uuid4().hex[:12].upper()}",
            kundenname=daten.kundenname,
            email=daten.email,
            telefon=daten.telefon,
            strasse=daten.strasse,
            plz=daten.plz,
            stadt=daten.stadt,
            lieferhinweis=daten.lieferhinweis,
            gesamtbetrag=gesamtbetrag,
            zahlungsmethode="paypal",
            zahlungsstatus="offen",
            bestellstatus="neu",
            positionen=positionen
        )

        db.add(neue_bestellung)
        db.commit()
        db.refresh(neue_bestellung)

        return {
            "nachricht": "Bestellung erfolgreich angelegt",
            "bestellnummer": neue_bestellung.bestellnummer,
            "gesamtbetrag": str(neue_bestellung.gesamtbetrag),
            "zahlungsstatus": neue_bestellung.zahlungsstatus
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Die Bestellung konnte nicht gespeichert werden."
        )




# ========================================
# PAYPAL – ZAHLUNG FÜR BESTELLUNG STARTEN
# ========================================

@app.post("/bestellungen/{bestellnummer}/paypal")
def paypal_zahlung_starten(
    bestellnummer: str,
    db: Session = Depends(get_db)
):
    try:
        # Bestellung in der Datenbank suchen
        bestellung = (
            db.query(Bestellung)
            .filter(
                Bestellung.bestellnummer == bestellnummer
            )
            .first()
        )

        if not bestellung:
            raise HTTPException(
                status_code=404,
                detail="Bestellung wurde nicht gefunden."
            )

        # Bereits bezahlte Bestellungen nicht erneut bezahlen lassen
        if bestellung.zahlungsstatus == "bezahlt":
            raise HTTPException(
                status_code=400,
                detail="Diese Bestellung wurde bereits bezahlt."
            )

        # PayPal-Zahlung erstellen
        paypal_daten = paypal_bestellung_erstellen(bestellung)

        # PayPal-Bestellnummer speichern
        bestellung.paypal_order_id = paypal_daten["paypal_order_id"]

        db.commit()

        return {
            "nachricht": "PayPal-Zahlung wurde erstellt.",
            "bestellnummer": bestellung.bestellnummer,
            "paypal_order_id": paypal_daten["paypal_order_id"],
            "freigabe_url": paypal_daten["freigabe_url"]
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="PayPal-Zahlung konnte nicht gespeichert werden."
        )





@app.post("/bestellungen/{bestellnummer}/paypal/capture")
def paypal_zahlung_abschliessen(
    bestellnummer: str,
    token: str,
    db: Session = Depends(get_db)
):
    try:
        # Bestellung sperren, damit sie nicht gleichzeitig
        # mehrfach verarbeitet werden kann.
        bestellung = (
            db.query(Bestellung)
            .filter(Bestellung.bestellnummer == bestellnummer)
            .with_for_update()
            .first()
        )

        if not bestellung:
            raise HTTPException(
                status_code=404,
                detail="Bestellung wurde nicht gefunden."
            )

        # Bereits bezahlte Bestellung nicht erneut bezahlen.
        # Fehlende E-Mails können unabhängig nachgeholt werden.
        if bestellung.zahlungsstatus == "bezahlt":

            # Kunden-E-Mail prüfen
            if bestellung.email_status in (
                "nicht_versendet",
                "fehlgeschlagen"
            ):
                email_status = kaufbestaetigung_versenden(
                    bestellung,
                    db
                )
            else:
                email_status = bestellung.email_status

            # Inhaber-E-Mail prüfen
            if bestellung.inhaber_email_status in (
                "nicht_versendet",
                "fehlgeschlagen"
            ):
                inhaber_email_status = inhaber_benachrichtigung_versenden(
                    bestellung,
                    db
                )
            else:
                inhaber_email_status = bestellung.inhaber_email_status

            return {
                "nachricht": "Diese Bestellung wurde bereits bezahlt.",
                "bestellnummer": bestellung.bestellnummer,
                "zahlungsstatus": "bezahlt",
                "email_status": email_status,
                "inhaber_email_status": inhaber_email_status
            }

        if not bestellung.paypal_order_id:
            raise HTTPException(
                status_code=400,
                detail="Es wurde keine PayPal-Zahlung gestartet."
            )

        if token != bestellung.paypal_order_id:
            raise HTTPException(
                status_code=400,
                detail="Die PayPal-Bestellnummer stimmt nicht überein."
            )

        # Produktmengen zusammenfassen, damit ein Produkt
        # auch bei mehreren Bestellpositionen korrekt geprüft wird.
        produkt_mengen = {}

        for position in bestellung.positionen:
            if position.produkt_id is None:
                raise HTTPException(
                    status_code=409,
                    detail=f"Produkt fehlt: {position.produktname}."
                )

            produkt_mengen[position.produkt_id] = (
                produkt_mengen.get(position.produkt_id, 0)
                + position.menge
            )

        # Alle betroffenen Produkte sperren und Lagerbestand prüfen.
        produkte = {}

        for produkt_id, menge in produkt_mengen.items():
            produkt = (
                db.query(Produkt)
                .filter(Produkt.id == produkt_id)
                .with_for_update()
                .first()
            )

            if not produkt:
                raise HTTPException(
                    status_code=409,
                    detail="Ein bestelltes Produkt wurde nicht gefunden."
                )

            if produkt.lagerbestand < menge:
                raise HTTPException(
                    status_code=409,
                    detail=f"Nicht genügend Lagerbestand für {produkt.name}."
                )

            produkte[produkt_id] = produkt

        # Erst jetzt die Zahlung bei PayPal endgültig einziehen.
        ergebnis = paypal_api_anfrage(
            "POST",
            f"/v2/checkout/orders/{bestellung.paypal_order_id}/capture",
            daten={},
            request_id=f"BW-CAPTURE-{bestellung.bestellnummer}"
        )

        if ergebnis.get("status") != "COMPLETED":
            raise HTTPException(
                status_code=400,
                detail="PayPal hat die Zahlung nicht abgeschlossen."
            )

        # Capture-Daten aus der PayPal-Antwort auslesen.
        captures = []

        for einheit in ergebnis.get("purchase_units", []):
            captures.extend(
                einheit.get("payments", {}).get("captures", [])
            )

        if len(captures) != 1:
            raise HTTPException(
                status_code=502,
                detail="PayPal hat keine eindeutige Zahlung geliefert."
            )

        capture = captures[0]

        if capture.get("status") != "COMPLETED":
            raise HTTPException(
                status_code=400,
                detail="Die PayPal-Zahlung ist nicht abgeschlossen."
            )

        capture_betrag = Decimal(capture["amount"]["value"])
        bestell_betrag = Decimal(str(bestellung.gesamtbetrag))

        if (
            capture["amount"]["currency_code"] != "EUR"
            or capture_betrag != bestell_betrag
        ):
            raise HTTPException(
                status_code=400,
                detail="Der PayPal-Betrag stimmt nicht mit der Bestellung überein."
            )

        capture_id = capture.get("id")

        if not capture_id:
            raise HTTPException(
                status_code=502,
                detail="PayPal hat keine Capture-ID geliefert."
            )

        # Lagerbestand reduzieren.
        for produkt_id, menge in produkt_mengen.items():
            produkte[produkt_id].lagerbestand -= menge

        # Zahlung und Capture-ID speichern.
        bestellung.paypal_capture_id = capture_id
        bestellung.zahlungsstatus = "bezahlt"

        # Zahlung und Lagerbestand speichern.
        db.commit()

        # Kaufbestätigung an den Kunden versenden.
        email_status = kaufbestaetigung_versenden(
            bestellung,
            db
        )

        # Separate Bestellbenachrichtigung an den Inhaber.
        inhaber_email_status = inhaber_benachrichtigung_versenden(
            bestellung,
            db
        )

        return {
            "nachricht": "PayPal-Zahlung erfolgreich abgeschlossen.",
            "bestellnummer": bestellung.bestellnummer,
            "zahlungsstatus": "bezahlt",
            "paypal_capture_id": capture_id,
            "betrag": str(capture_betrag),
            "email_status": email_status,
            "inhaber_email_status": inhaber_email_status
        }

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Die Zahlung konnte nicht in der Datenbank gespeichert werden."
        )





# ========================================


# ========================================
# PAYPAL – RÜCKKEHR OHNE SESSION-ZUORDNUNG
# ========================================

@app.post("/paypal/rueckkehr")
def paypal_rueckkehr_zuordnen(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Ordnet die PayPal-Rückkehr über die serverseitig gespeicherte
    PayPal-Order-ID zu. Der Browser muss keine Bestellnummer
    im sessionStorage behalten.
    """
    if not token or len(token) > 128:
        raise HTTPException(
            status_code=400,
            detail="Ungültige PayPal-Bestellnummer."
        )

    bestellung = (
        db.query(Bestellung)
        .filter(Bestellung.paypal_order_id == token)
        .first()
    )

    if not bestellung:
        raise HTTPException(
            status_code=404,
            detail="Keine passende ROSEN-&-BLÄTTER-Bestellung zu dieser PayPal-Zahlung gefunden."
        )

    bestellnummer = bestellung.bestellnummer
    betrag = str(bestellung.gesamtbetrag)

    ergebnis = paypal_zahlung_abschliessen(
        bestellnummer,
        token,
        db
    )

    return {
        **ergebnis,
        "bestellnummer": bestellnummer,
        "betrag": ergebnis.get("betrag", betrag),
        "zahlungsstatus": ergebnis.get("zahlungsstatus")
    }


# ADMIN: ALLE BESTELLUNGEN ANZEIGEN
# ========================================

@app.get("/admin/bestellungen")
def admin_alle_bestellungen(
    db: Session = Depends(get_db),
    admin: str = Depends(admin_pruefen)
):
    bestellungen = (
        db.query(Bestellung)
        .order_by(Bestellung.erstellt_am.desc())
        .all()
    )

    ergebnis = []

    for bestellung in bestellungen:
        positionen = []

        for position in bestellung.positionen:
            produkt = None

            if position.produkt_id:
                produkt = (
                    db.query(Produkt)
                    .filter(Produkt.id == position.produkt_id)
                    .first()
                )

            positionen.append({
                "produkt_id": position.produkt_id,
                "produktname": position.produktname,
                "einzelpreis": str(position.einzelpreis),
                "menge": position.menge,
                "bild_url": produkt.bild_url if produkt else None
            })

        ergebnis.append({
            "id": bestellung.id,
            "bestellnummer": bestellung.bestellnummer,
            "kundenname": bestellung.kundenname,
            "email": bestellung.email,
            "telefon": bestellung.telefon,
            "strasse": bestellung.strasse,
            "plz": bestellung.plz,
            "stadt": bestellung.stadt,
            "lieferhinweis": bestellung.lieferhinweis,
            "gesamtbetrag": str(bestellung.gesamtbetrag),
            "zahlungsmethode": bestellung.zahlungsmethode,
            "zahlungsstatus": bestellung.zahlungsstatus,
            "bestellstatus": bestellung.bestellstatus,
            "erstellt_am": (
                bestellung.erstellt_am.isoformat()
                if bestellung.erstellt_am else None
            ),
            "positionen": positionen
        })

    return ergebnis




# ========================================
# ADMIN: BESTELLSTATUS ÄNDERN
# ========================================
@app.patch("/admin/bestellungen/{bestellung_id}/status")
def bestellstatus_aendern(
    bestellung_id: int,
    daten: BestellstatusAendern,
    db: Session = Depends(get_db),
    admin: str = Depends(admin_pruefen)
):
    bestellung = db.query(Bestellung).filter(
        Bestellung.id == bestellung_id
    ).first()

    if not bestellung:
        raise HTTPException(
            status_code=404,
            detail="Bestellung nicht gefunden."
        )

    bestellung.bestellstatus = daten.bestellstatus

    try:
        db.commit()
        db.refresh(bestellung)

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Bestellstatus konnte nicht geändert werden."
        )

    return {
        "nachricht": "Bestellstatus erfolgreich geändert.",
        "bestellnummer": bestellung.bestellnummer,
        "bestellstatus": bestellung.bestellstatus
    }


@app.delete("/admin/bestellungen/{bestellung_id}")
def bestellung_loeschen(
    bestellung_id: int,
    db: Session = Depends(get_db),
    admin: str = Depends(admin_pruefen)
):
    bestellung = db.query(Bestellung).filter(
        Bestellung.id == bestellung_id
    ).first()

    if not bestellung:
        raise HTTPException(
            status_code=404,
            detail="Bestellung nicht gefunden."
        )

    try:
        db.delete(bestellung)
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Bestellung konnte nicht gelöscht werden."
        )

    return {
        "nachricht": "Bestellung erfolgreich gelöscht.",
        "bestellnummer": bestellung.bestellnummer
    }



# ========================================
# PAYPAL WEBHOOK – ZAHLUNGSBESTÄTIGUNG
# ========================================

@app.post("/paypal/webhook")
async def paypal_webhook_empfangen(
    request: Request,
    db: Session = Depends(get_db)
):

    # Webhook-ID muss konfiguriert sein
    if not PAYPAL_WEBHOOK_ID:
        raise HTTPException(
            status_code=503,
            detail="PayPal Webhook-ID ist noch nicht konfiguriert."
        )

    # Originale PayPal-Nachricht empfangen
    try:
        raw_body = await request.body()
        event = json.loads(raw_body)

    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail="Ungültige PayPal-Nachricht."
        )

    # Erforderliche PayPal-Sicherheitsheader auslesen
    transmission_id = request.headers.get(
        "paypal-transmission-id"
    )

    transmission_time = request.headers.get(
        "paypal-transmission-time"
    )

    cert_url = request.headers.get(
        "paypal-cert-url"
    )

    auth_algo = request.headers.get(
        "paypal-auth-algo"
    )

    transmission_sig = request.headers.get(
        "paypal-transmission-sig"
    )

    if not all([
        transmission_id,
        transmission_time,
        cert_url,
        auth_algo,
        transmission_sig
    ]):
        raise HTTPException(
            status_code=400,
            detail="PayPal-Sicherheitsinformationen fehlen."
        )

    # ========================================
    # SIGNATUR BEI PAYPAL ÜBERPRÜFEN
    # ========================================

    verifikationsdaten = {
        "transmission_id": transmission_id,
        "transmission_time": transmission_time,
        "cert_url": cert_url,
        "auth_algo": auth_algo,
        "transmission_sig": transmission_sig,
        "webhook_id": PAYPAL_WEBHOOK_ID,
        "webhook_event": event
    }

    verifikation = paypal_api_anfrage(
        "POST",
        "/v1/notifications/verify-webhook-signature",
        daten=verifikationsdaten
    )

    if verifikation.get("verification_status") != "SUCCESS":
        raise HTTPException(
            status_code=400,
            detail="PayPal Webhook-Signatur ungültig."
        )

    # ========================================
    # EREIGNIS AUSWERTEN
    # ========================================

    ereignis = event.get("event_type")

    # Nur genehmigte Bestellungen verarbeiten
    if ereignis != "CHECKOUT.ORDER.APPROVED":
        return {
            "empfangen": True,
            "verarbeitet": False,
            "ereignis": ereignis
        }

    paypal_order_id = event.get(
        "resource", {}
    ).get("id")

    if not paypal_order_id:
        raise HTTPException(
            status_code=400,
            detail="PayPal-Bestellnummer fehlt."
        )

    # ========================================
    # ZUGEHÖRIGE BESTELLUNG FINDEN
    # ========================================

    bestellung = (
        db.query(Bestellung)
        .filter(
            Bestellung.paypal_order_id == paypal_order_id
        )
        .first()
    )

    if not bestellung:
        print(
            "PayPal Webhook: Keine passende Bestellung gefunden:",
            paypal_order_id
        )

        return {
            "empfangen": True,
            "verarbeitet": False,
            "grund": "Keine zugehörige Bestellung gefunden."
        }

    # ========================================
    # ZAHLUNG ABSCHLIESSEN
    # ========================================

    ergebnis = paypal_zahlung_abschliessen(
        bestellung.bestellnummer,
        paypal_order_id,
        db
    )

    print(
        "PayPal Webhook verarbeitet:",
        bestellung.bestellnummer,
        ergebnis.get("zahlungsstatus")
    )

    return {
        "empfangen": True,
        "verarbeitet": True,
        "bestellnummer": bestellung.bestellnummer,
        "zahlungsstatus": ergebnis.get("zahlungsstatus")
    }

