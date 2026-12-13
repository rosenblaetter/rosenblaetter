import os
import secrets
import bcrypt
from getpass import getpass
from pathlib import Path

env_datei = Path(".env")

print("\n=== BLUMENWELT – Admin-Zugang einrichten ===\n")

benutzername = input("Admin-Benutzername [blumenwelt-admin]: ").strip()

if not benutzername:
    benutzername = "blumenwelt-admin"

if len(benutzername) < 4:
    raise SystemExit("Der Benutzername muss mindestens 4 Zeichen lang sein.")

passwort = getpass("Neues Admin-Passwort: ")
bestaetigung = getpass("Passwort wiederholen: ")

if passwort != bestaetigung:
    raise SystemExit("Die Passwörter stimmen nicht überein.")

if len(passwort) < 14:
    raise SystemExit("Das Passwort muss mindestens 14 Zeichen lang sein.")

if len(passwort.encode("utf-8")) > 72:
    raise SystemExit("Das Passwort darf höchstens 72 UTF-8-Bytes lang sein.")

passwort_hash = bcrypt.hashpw(
    passwort.encode("utf-8"),
    bcrypt.gensalt(rounds=12)
).decode("utf-8")

geheimer_schluessel = secrets.token_urlsafe(64)

neue_werte = {
    "ADMIN_USERNAME": benutzername,
    "ADMIN_PASSWORD_HASH": passwort_hash,
    "SECRET_KEY": geheimer_schluessel
}

# Vorhandene andere Einstellungen in .env erhalten
zeilen = []

if env_datei.exists():
    zeilen = env_datei.read_text(encoding="utf-8").splitlines()

aktualisiert = set()
neue_zeilen = []

for zeile in zeilen:
    schluessel = zeile.split("=", 1)[0].strip() if "=" in zeile else ""

    if schluessel in neue_werte:
        neue_zeilen.append(f"{schluessel}={neue_werte[schluessel]}")
        aktualisiert.add(schluessel)
    else:
        neue_zeilen.append(zeile)

for schluessel, wert in neue_werte.items():
    if schluessel not in aktualisiert:
        neue_zeilen.append(f"{schluessel}={wert}")

env_datei.write_text("\n".join(neue_zeilen) + "\n", encoding="utf-8")
os.chmod(env_datei, 0o600)

print("\nAdmin-Zugang wurde eingerichtet.")
print("Passwort sicher gehasht.")
print("Geheimer Schlüssel wurde erzeugt.")
print("Dateiberechtigung: nur dein Benutzer darf .env lesen und ändern.")

