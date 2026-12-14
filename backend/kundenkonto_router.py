"""
Customer account router for ROSEN & BLÄTTER.

Integration draft only. See backend/KUNDENKONTO_INTEGRATION.md before enabling.
This module does not alter admin authentication or PayPal routes.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import html
import os
import re
import secrets
import json
import urllib.error
import urllib.request

import bcrypt
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from models import Bestellung, Kunde, PasswortResetToken, Produkt

load_dotenv()

router = APIRouter(prefix="/kunden", tags=["Kundenkonto"])
kunden_oauth2 = OAuth2PasswordBearer(tokenUrl="/kunden/login", auto_error=False)

JWT_SECRET = os.getenv("SECRET_KEY")
JWT_ALGORITHM = "HS256"  # Muss zum bestehenden Admin-/Backend-Schlüsselverfahren passen.
TOKEN_MINUTES = int(os.getenv("KUNDEN_TOKEN_MINUTES", "720"))
EMAIL_TOKEN_MINUTES = int(os.getenv("KUNDEN_EMAIL_TOKEN_MINUTES", "30"))
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class RegistrierungDaten(BaseModel):
    vorname: str = Field(min_length=1, max_length=100)
    nachname: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=200)
    passwort: str = Field(min_length=8, max_length=128)
    telefon: str | None = Field(default=None, max_length=40)


class LoginDaten(BaseModel):
    email: str = Field(min_length=5, max_length=200)
    passwort: str = Field(min_length=1, max_length=128)


class ProfilDaten(BaseModel):
    vorname: str | None = Field(default=None, min_length=1, max_length=100)
    nachname: str | None = Field(default=None, min_length=1, max_length=100)
    telefon: str | None = Field(default=None, max_length=40)
    strasse: str | None = Field(default=None, max_length=200)
    plz: str | None = Field(default=None, max_length=12)
    stadt: str | None = Field(default=None, max_length=120)


class EmailAenderungDaten(BaseModel):
    neue_email: str = Field(min_length=5, max_length=200)


class EmailBestaetigungDaten(BaseModel):
    token: str = Field(min_length=20, max_length=200)


class PasswortVergessenDaten(BaseModel):
    email: str = Field(min_length=5, max_length=200)


class PasswortZuruecksetzenDaten(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    passwort: str = Field(min_length=8, max_length=128)


def _email_normalisieren(email: str) -> str:
    wert = email.strip().lower()
    if not EMAIL_PATTERN.match(wert):
        raise HTTPException(status_code=422, detail="Bitte eine gültige E-Mail-Adresse eingeben.")
    return wert


def _kunde_ausgeben(kunde: Kunde) -> dict:
    return {
        "id": kunde.id,
        "vorname": kunde.vorname,
        "nachname": kunde.nachname,
        "kundenname": f"{kunde.vorname} {kunde.nachname}".strip(),
        "email": kunde.email,
        "telefon": kunde.telefon,
        "strasse": kunde.strasse,
        "plz": kunde.plz,
        "stadt": kunde.stadt,
    }


def _token_erstellen(kunde: Kunde) -> str:
    if not JWT_SECRET:
        raise HTTPException(status_code=500, detail="Kundenanmeldung ist serverseitig nicht konfiguriert.")
    jetzt = datetime.now(timezone.utc)
    payload = {
        "sub": str(kunde.id),
        "typ": "kunde",
        "iat": jetzt,
        "exp": jetzt + timedelta(minutes=TOKEN_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def aktueller_kunde(
    token: str | None = Depends(kunden_oauth2),
    db: Session = Depends(get_db),
) -> Kunde:
    if not token or not JWT_SECRET:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bitte anmelden.")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("typ") != "kunde":
            raise HTTPException(status_code=401, detail="Ungültige Kundenanmeldung.")
        kunde_id = int(payload.get("sub", ""))
    except (JWTError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Kundenanmeldung ist abgelaufen oder ungültig.")
    kunde = db.get(Kunde, kunde_id)
    if not kunde or not kunde.aktiv:
        raise HTTPException(status_code=401, detail="Kundenkonto ist nicht verfügbar.")
    return kunde


def optionaler_kunde_id(token: str | None, db: Session) -> int | None:
    """
    Optionaler Auth-Check ausschließlich für das Anlegen neuer Bestellungen.
    Kein oder ungültiger Kundentoken bedeutet Gastbestellung, nicht Checkout-Abbruch.
    """
    if not token or not JWT_SECRET:
        return None
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        if payload.get("typ") != "kunde":
            return None
        kunde_id = int(payload.get("sub", ""))
        kunde = db.get(Kunde, kunde_id)
        return kunde.id if kunde and kunde.aktiv else None
    except (JWTError, ValueError, TypeError):
        return None


def _brevo_email_senden(empfaenger: str, betreff: str, html_inhalt: str) -> None:
    api_key = os.getenv("BREVO_API_KEY")
    # Entspricht dem bereits im bestehenden main.py verwendeten Brevo-Absender.
    sender_email = os.getenv("BREVO_SENDER_EMAIL", "mani8klein1@gmail.com")
    sender_name = os.getenv("BREVO_SENDER_NAME", "ROSEN & BLÄTTER")
    if not api_key or not sender_email:
        raise RuntimeError("Brevo-Absender oder API-Schlüssel ist nicht konfiguriert.")
    payload = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": empfaenger}],
        "subject": betreff,
        "htmlContent": html_inhalt,
    }
    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            if response.status not in (200, 201, 202):
                raise RuntimeError(
                    f"Brevo konnte die E-Mail nicht senden (HTTP {response.status})."
                )
    except urllib.error.HTTPError as exc:
        raise RuntimeError(
            f"Brevo konnte die E-Mail nicht senden (HTTP {exc.code})."
        ) from exc


@router.post("/passwort-vergessen")
def passwort_vergessen(daten: PasswortVergessenDaten, db: Session = Depends(get_db)):
    """
    Gibt immer dieselbe Antwort zurück, damit nicht erkennbar ist,
    ob eine E-Mail-Adresse zu einem Kundenkonto gehört.
    Pro Kundenkonto werden höchstens drei Anfragen pro Stunde versendet.
    """
    email = _email_normalisieren(daten.email)
    allgemeine_antwort = {
        "nachricht": (
            "Wenn ein Kundenkonto zu dieser E-Mail-Adresse existiert, "
            "erhalten Sie in Kürze eine E-Mail mit einem Link zum Zurücksetzen "
            "des Passworts."
        )
    }

    kunde = db.query(Kunde).filter(Kunde.email == email).first()
    if not kunde or not kunde.aktiv:
        return allgemeine_antwort

    jetzt = datetime.utcnow()
    anfragen = (
        db.query(PasswortResetToken)
        .filter(
            PasswortResetToken.kunde_id == kunde.id,
            PasswortResetToken.erstellt_am >= jetzt - timedelta(hours=1),
        )
        .count()
    )
    if anfragen >= 3:
        return allgemeine_antwort

    # Vorherige, noch offene Links werden ungültig.
    db.query(PasswortResetToken).filter(
        PasswortResetToken.kunde_id == kunde.id,
        PasswortResetToken.verwendet_am.is_(None),
    ).update(
        {PasswortResetToken.verwendet_am: jetzt},
        synchronize_session=False,
    )

    raw_token = secrets.token_urlsafe(32)
    reset_token = PasswortResetToken(
        kunde_id=kunde.id,
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        gueltig_bis=jetzt + timedelta(minutes=30),
    )
    db.add(reset_token)
    db.commit()

    basis_url = os.getenv(
        "PASSWORT_RESET_URL",
        "https://rosenblaetter.github.io/rosenblaetter/passwort-zuruecksetzen.html",
    )
    link = f"{basis_url}?token={raw_token}"
    sicherer_name = html.escape(kunde.vorname or "Kunde")
    html_inhalt = (
        "<div style='font-family:Arial,sans-serif;color:#333;max-width:620px;margin:auto'>"
        "<h2 style='color:#1A4D46'>ROSEN &amp; BLÄTTER</h2>"
        f"<p>Hallo {sicherer_name},</p>"
        "<p>Sie haben angefordert, das Passwort für Ihr Kundenkonto zurückzusetzen.</p>"
        "<p>Über den folgenden Link können Sie innerhalb von 30 Minuten ein neues Passwort festlegen:</p>"
        f"<p><a href=\"{html.escape(link, quote=True)}\" "
        "style='display:inline-block;padding:12px 20px;background:#1A4D46;color:#fff;"
        "text-decoration:none;border-radius:6px'>Neues Passwort festlegen</a></p>"
        "<p>Der Link kann nur einmal verwendet werden. Wenn Sie diese Anfrage nicht "
        "gestellt haben, können Sie diese E-Mail ignorieren.</p>"
        "<p>Ihr Team von ROSEN &amp; BLÄTTER</p></div>"
    )
    try:
        _brevo_email_senden(
            kunde.email,
            "Passwort zurücksetzen – ROSEN & BLÄTTER",
            html_inhalt,
        )
    except Exception:
        reset_token.verwendet_am = datetime.utcnow()
        db.commit()
        # Keine Information über den Kontostatus oder den Mailversand preisgeben.
        return allgemeine_antwort

    return allgemeine_antwort


@router.post("/passwort-zuruecksetzen")
def passwort_zuruecksetzen(
    daten: PasswortZuruecksetzenDaten,
    db: Session = Depends(get_db),
):
    if len(daten.passwort.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=422,
            detail="Das Passwort darf höchstens 72 UTF-8-Bytes lang sein.",
        )

    token_hash = hashlib.sha256(daten.token.encode("utf-8")).hexdigest()
    jetzt = datetime.utcnow()
    reset_token = (
        db.query(PasswortResetToken)
        .filter(PasswortResetToken.token_hash == token_hash)
        .with_for_update()
        .first()
    )
    if (
        not reset_token
        or reset_token.verwendet_am is not None
        or reset_token.gueltig_bis <= jetzt
    ):
        raise HTTPException(
            status_code=400,
            detail="Der Link ist ungültig oder abgelaufen. Bitte fordern Sie einen neuen Link an.",
        )

    kunde = db.get(Kunde, reset_token.kunde_id)
    if not kunde or not kunde.aktiv:
        raise HTTPException(
            status_code=400,
            detail="Der Link ist ungültig oder abgelaufen. Bitte fordern Sie einen neuen Link an.",
        )

    kunde.passwort_hash = bcrypt.hashpw(
        daten.passwort.encode("utf-8"),
        bcrypt.gensalt(),
    ).decode("utf-8")
    reset_token.verwendet_am = jetzt

    # Alle weiteren Reset-Links dieses Kontos ebenfalls ungültig machen.
    db.query(PasswortResetToken).filter(
        PasswortResetToken.kunde_id == kunde.id,
        PasswortResetToken.id != reset_token.id,
        PasswortResetToken.verwendet_am.is_(None),
    ).update(
        {PasswortResetToken.verwendet_am: jetzt},
        synchronize_session=False,
    )
    db.commit()

    # Sicherheitsbenachrichtigung nach erfolgreicher Speicherung versenden.
    # Ein Mailfehler darf die bereits erfolgreiche Passwortänderung nicht rückgängig machen.
    zeitpunkt = datetime.now().astimezone().strftime("%d.%m.%Y um %H:%M Uhr")
    sicherer_vorname = html.escape(kunde.vorname or "Kunde")
    bestaetigungs_mail = (
        "<div style='font-family:Arial,sans-serif;line-height:1.6;color:#26352f'>"
        "<h2 style='color:#1A4D46'>Passwort erfolgreich geändert</h2>"
        f"<p>Hallo {sicherer_vorname},</p>"
        "<p>das Passwort für Ihr Kundenkonto bei ROSEN &amp; BLÄTTER wurde "
        "soeben erfolgreich geändert.</p>"
        f"<p><strong>Datum und Uhrzeit:</strong> {zeitpunkt}</p>"
        "<p>Wenn Sie diese Änderung nicht selbst vorgenommen haben, "
        "kontaktieren Sie uns bitte umgehend und sichern Sie Ihr E-Mail-Konto.</p>"
        "<p>Aus Sicherheitsgründen enthält diese E-Mail weder Ihr Passwort "
        "noch einen Link zur Anmeldung.</p>"
        "<p>Ihr Team von ROSEN &amp; BLÄTTER</p></div>"
    )
    try:
        _brevo_email_senden(
            kunde.email,
            "Ihr Passwort wurde geändert – ROSEN & BLÄTTER",
            bestaetigungs_mail,
        )
    except Exception as exc:
        # Die Passwortänderung ist bereits gespeichert; Mailversand separat protokollieren.
        print(f"Warnung: Passwortänderungs-Benachrichtigung konnte nicht versendet werden: {exc}")

    return {
        "nachricht": (
            "Ihr Passwort wurde erfolgreich geändert. "
            "Sie können sich jetzt mit dem neuen Passwort anmelden."
        )
    }


@router.post("/registrieren", status_code=status.HTTP_201_CREATED)
def kunde_registrieren(daten: RegistrierungDaten, db: Session = Depends(get_db)):
    vorname = daten.vorname.strip()
    nachname = daten.nachname.strip()
    if not vorname or not nachname:
        raise HTTPException(status_code=422, detail="Bitte Vor- und Nachnamen eingeben.")
    if len(daten.passwort.encode("utf-8")) > 72:
        raise HTTPException(status_code=422, detail="Das Passwort darf höchstens 72 UTF-8-Bytes lang sein.")
    email = _email_normalisieren(daten.email)
    vorhanden = db.query(Kunde).filter(Kunde.email == email).first()
    if vorhanden:
        raise HTTPException(status_code=409, detail="Mit dieser E-Mail-Adresse besteht bereits ein Konto.")

    kunde = Kunde(
        vorname=vorname,
        nachname=nachname,
        email=email,
        passwort_hash=bcrypt.hashpw(daten.passwort.encode("utf-8"), bcrypt.gensalt()).decode("utf-8"),
        telefon=(daten.telefon or "").strip() or None,
        aktiv=True,
    )
    db.add(kunde)
    db.commit()
    db.refresh(kunde)
    return {"nachricht": "Registrierung erfolgreich. Sie können sich jetzt anmelden.", "kunde": _kunde_ausgeben(kunde)}


@router.post("/login")
def kunde_anmelden(daten: LoginDaten, db: Session = Depends(get_db)):
    email = _email_normalisieren(daten.email)
    kunde = db.query(Kunde).filter(Kunde.email == email).first()
    # Gleiche Meldung bei unbekannter E-Mail und falschem Passwort.
    if not kunde or not kunde.aktiv:
        raise HTTPException(status_code=401, detail="E-Mail-Adresse oder Passwort ist falsch.")
    try:
        korrekt = bcrypt.checkpw(daten.passwort.encode("utf-8"), kunde.passwort_hash.encode("utf-8"))
    except (ValueError, AttributeError):
        korrekt = False
    if not korrekt:
        raise HTTPException(status_code=401, detail="E-Mail-Adresse oder Passwort ist falsch.")
    return {"access_token": _token_erstellen(kunde), "token_type": "bearer", "kunde": _kunde_ausgeben(kunde)}


@router.get("/me")
def eigenes_profil(kunde: Kunde = Depends(aktueller_kunde)):
    return {"kunde": _kunde_ausgeben(kunde)}


@router.patch("/me")
def profil_aendern(
    daten: ProfilDaten,
    kunde: Kunde = Depends(aktueller_kunde),
    db: Session = Depends(get_db),
):
    for feld, wert in daten.dict(exclude_unset=True).items():
        setattr(kunde, feld, wert.strip() if isinstance(wert, str) else wert)
    db.commit()
    db.refresh(kunde)
    return {"nachricht": "Profil gespeichert.", "kunde": _kunde_ausgeben(kunde)}


@router.get("/bestellungen")
def eigene_bestellungen(
    kunde: Kunde = Depends(aktueller_kunde),
    db: Session = Depends(get_db),
):
    bestellungen = (
        db.query(Bestellung)
        .filter(Bestellung.kunde_id == kunde.id)
        .order_by(Bestellung.erstellt_am.desc())
        .all()
    )
    return {
        "bestellungen": [
            {
                "bestellnummer": bestellung.bestellnummer,
                "erstellt_am": bestellung.erstellt_am,
                "bestellstatus": bestellung.bestellstatus,
                "zahlungsstatus": bestellung.zahlungsstatus,
                "gesamtbetrag": bestellung.gesamtbetrag,
                "positionen": [
                    {
                        "produktname": position.produktname,
                        "einzelpreis": position.einzelpreis,
                        "menge": position.menge,
                        "bild_url": (
                            db.query(Produkt.bild_url)
                            .filter(Produkt.id == position.produkt_id)
                            .scalar()
                        ),
                    }
                    for position in bestellung.positionen
                ],
            }
            for bestellung in bestellungen
        ]
    }


@router.post("/email-aenderung/anfordern")
def email_aenderung_anfordern(
    daten: EmailAenderungDaten,
    kunde: Kunde = Depends(aktueller_kunde),
    db: Session = Depends(get_db),
):
    neue_email = _email_normalisieren(daten.neue_email)
    if neue_email == kunde.email:
        raise HTTPException(status_code=400, detail="Das ist bereits Ihre aktuelle E-Mail-Adresse.")
    belegt = db.query(Kunde).filter(Kunde.email == neue_email, Kunde.id != kunde.id).first()
    if belegt:
        raise HTTPException(status_code=409, detail="Diese E-Mail-Adresse wird bereits verwendet.")

    raw_token = secrets.token_urlsafe(32)
    kunde.email_aenderung_token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    kunde.email_aenderung_neu = neue_email
    kunde.email_aenderung_gueltig_bis = datetime.utcnow() + timedelta(minutes=EMAIL_TOKEN_MINUTES)
    db.commit()

    basis_url = os.getenv("KUNDENKONTO_URL", "https://rosenblaetter.github.io/rosenblaetter/konto.html")
    link = f"{basis_url}?email_token={raw_token}"
    sichere_email = html.escape(neue_email)
    html_inhalt = (
        "<p>Sie haben eine Änderung Ihrer E-Mail-Adresse für ROSEN &amp; BLÄTTER angefordert.</p>"
        f"<p>Bitte bestätigen Sie die neue Adresse <strong>{sichere_email}</strong> innerhalb von {EMAIL_TOKEN_MINUTES} Minuten:</p>"
        f'<p><a href="{html.escape(link, quote=True)}">Neue E-Mail-Adresse bestätigen</a></p>'
        "<p>Wenn Sie diese Änderung nicht angefordert haben, können Sie diese Nachricht ignorieren.</p>"
    )
    try:
        _brevo_email_senden(neue_email, "E-Mail-Adresse bestätigen – ROSEN & BLÄTTER", html_inhalt)
    except Exception as exc:
        kunde.email_aenderung_token_hash = None
        kunde.email_aenderung_neu = None
        kunde.email_aenderung_gueltig_bis = None
        db.commit()
        raise HTTPException(status_code=502, detail="Die Bestätigungs-E-Mail konnte nicht versendet werden.") from exc

    return {"nachricht": "Bestätigungslink wurde an die neue E-Mail-Adresse gesendet."}


@router.post("/email-aenderung/bestaetigen")
def email_aenderung_bestaetigen(daten: EmailBestaetigungDaten, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(daten.token.encode("utf-8")).hexdigest()
    kunde = db.query(Kunde).filter(Kunde.email_aenderung_token_hash == token_hash).first()
    if not kunde or not kunde.email_aenderung_neu or not kunde.email_aenderung_gueltig_bis:
        raise HTTPException(status_code=400, detail="Der Bestätigungslink ist ungültig oder wurde bereits verwendet.")
    if kunde.email_aenderung_gueltig_bis < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Der Bestätigungslink ist abgelaufen.")
    belegt = db.query(Kunde).filter(Kunde.email == kunde.email_aenderung_neu, Kunde.id != kunde.id).first()
    if belegt:
        raise HTTPException(status_code=409, detail="Diese E-Mail-Adresse wird inzwischen bereits verwendet.")

    kunde.email = kunde.email_aenderung_neu
    kunde.email_aenderung_token_hash = None
    kunde.email_aenderung_neu = None
    kunde.email_aenderung_gueltig_bis = None
    db.commit()
    return {"nachricht": "E-Mail-Adresse erfolgreich bestätigt."}
