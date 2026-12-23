# ROSEN & BLÄTTER

**ROSEN · BLUMEN · GESCHENKE**

Eine mehrseitige Blumen-Shop-Website mit Produktkatalog, Warenkorb, Checkout, Kundenbereich und separater Admin-Verwaltung. Das Frontend wird über GitHub Pages veröffentlicht; die Python-API läuft getrennt davon auf Uberspace.

## Projektarbeit

Das Projekt umfasst die Konzeption und Umsetzung einer mehrseitigen Shop-Oberfläche sowie die Anbindung an ein eigenes Python-/FastAPI-Backend. Dazu gehören unter anderem Produktdarstellung, Warenkorb, Bestellablauf, PayPal-Zahlung, E-Mail-Bestätigungen und die Admin-Verwaltung. Frontend und Backend wurden getrennt bereitgestellt und miteinander verbunden.

- **Website:** https://rosenblaetter.github.io/rosenblaetter/
- **Repository:** https://github.com/rosenblaetter/rosenblaetter
- **API-Basisadresse:** https://casalivr.uber.space/blumenwelt-api

---

## Funktionen

### Website und Shop
- Startseite mit Markenauftritt und Banner
- Produktbereiche für Blumensträuße, Pflanzen und Geschenkideen
- Zusätzliche Seite für Hochzeiten
- Produktdarstellung mit Bildern, Beschreibungen und Preisen
- Warenkorb und Bestellformular
- Mehrsprachige Inhalte (Deutsch, Türkisch und Russisch)
- Kundenbereich mit Konto- und Profilfunktionen im Frontend

### Bestellung und Zahlung
- Bestellungen werden über die FastAPI-Schnittstelle verarbeitet.
- PayPal ist als Zahlungsanbieter eingebunden.
- Nach erfolgreicher Zahlungsbestätigung wird der Warenkorb geleert.
- Bestellbestätigungen werden über Brevo versendet.
- Lagerbestände und Bestellstatus werden im Backend verwaltet.

### Administration
- Geschützter Admin-Login
- Produkte anlegen, bearbeiten, aktivieren/deaktivieren und löschen
- Produktbilder hochladen
- Bestellungen anzeigen und verwalten
- Bestellstatus bearbeiten und Lieferscheine drucken

---

## Technologie

| Bereich | Technologien |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| Datenbank | MariaDB / MySQL, SQLAlchemy |
| Authentifizierung | JWT, bcrypt |
| Zahlung | PayPal API |
| E-Mail | Brevo |
| Hosting Frontend | GitHub Pages |
| Hosting Backend | Uberspace |

---

## Projektstruktur

```text
rosenblaetter/
├── index.html
├── style.css
├── script.js
├── produkte.js
├── blumenstraeusse.html
├── pflanzen.html
├── geschenkideen.html
├── hochzeiten.html
├── warenkorb.html
├── warenkorb.js
├── checkout.html
├── checkout.js
├── danke.html
├── konto.html
├── konto.js
├── passwort-zuruecksetzen.html
├── passwort-zuruecksetzen.js
├── admin.html
├── admin.js
├── admin-dashboard.html
├── admin-dashboard.js
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── kundenkonto_router.py
│   ├── migration_kundenkonto.py
│   └── setup_admin.py
├── bannerrosenblaetter.png
└── blumenweltbanner.png
```

Die Liste zeigt die wichtigsten Projektdateien. Bilddateien und weitere Dokumentationen sind ebenfalls im Repository enthalten.

---

## 📸 Screenshots

### Erfolgreiche Testbestellung
![Erfolgreiche Testbestellung](screenshots/testbestellung_erfolgreich.png)

### Swagger – Bestell-API
![Swagger-Dokumentation der Bestell-API](screenshots/swagger-bestellung-api.png)

### Produktverwaltung
![Produktverwaltung](screenshots/produktverwaltung.png)

### Meine Produkte
![Meine Produkte](screenshots/produktverwaltung_meineProdukte.png)

### Meine Bestellungen
![Meine Bestellungen](screenshots/produktverwaltung_meineBestellungen.png)

### Neues Produkt hinzufügen
![Neues Produkt hinzufügen](screenshots/produktverwaltung_neues_produkt_hinzufuegen.png)

### Kunden-Bestellbestätigung (E-Mail)
![Kunden-Bestellbestätigung](screenshots/email_vielen_dank_fuer_deine_bestellung.png)

### Admin-Benachrichtigung über eine bezahlte Bestellung (E-Mail)
![Admin-Benachrichtigung](screenshots/email_neue_bezahlte_bestellung.png)

### PayPal-Zahlung starten
![PayPal-Zahlung starten](screenshots/mitPayPalZahlen.png)

### PayPal-Checkout und Zahlungsbetrag
![PayPal-Checkout und Zahlungsbetrag](screenshots/payPalCheckout.png)


---

## 💻 Lokale Installation

So kannst du ROSEN & BLÄTTER auf deinem eigenen Rechner öffnen und testen.

### Voraussetzungen

- [Git](https://git-scm.com/downloads)
- [Python 3](https://www.python.org/downloads/) (für den lokalen Webserver)

### 1. Repository klonen

Öffne ein Terminal und führe diese Befehle aus:

```bash
git clone https://github.com/rosenblaetter/rosenblaetter.git
cd rosenblaetter
```

### 2. Lokalen Webserver starten

Starte den Webserver direkt im Projektordner:

```bash
python -m http.server 5500
```

Unter Windows kann alternativ `py -m http.server 5500` verwendet werden.

### 3. Website im Browser öffnen

Rufe diese Adresse auf:

```text
http://localhost:5500
```

Alternativ kannst du in Visual Studio Code die Erweiterung **Live Server** verwenden.

### Durchgeführter lokaler Frontend-Test

Das Frontend wurde zusätzlich lokal unter `http://localhost:5500` gestartet und getestet. Dabei wurden Navigation, Produktanzeige, Warenkorb, der Bestellablauf mit PayPal, die Bestätigungs-E-Mail und die Anzeige der Bestellung im Admin-Bereich geprüft.

**Einordnung:** Bei diesem Test lief nur das Frontend lokal auf dem Rechner. Die API, Datenbank und angebundenen Zahlungs- und E-Mail-Dienste wurden weiterhin über die konfigurierte Uberspace-Umgebung verwendet. Es war daher kein vollständiger lokaler Start des Backends.

### 4. Hinweis zum Backend

Mit den obigen Schritten startest du nur das Frontend. Die Website verwendet weiterhin die konfigurierte API-Adresse auf Uberspace:

```text
https://casalivr.uber.space/blumenwelt-api
```

Das FastAPI-Backend wird separat betrieben. Für einen vollständigen lokalen Backend-Start müssen zuerst eine eigene MariaDB-/MySQL-Datenbank, die Datenbankverbindung und die benötigten Python-Abhängigkeiten eingerichtet werden. Eine fertige lokale Backend-Konfiguration und eine `requirements.txt` sind derzeit nicht im Repository enthalten.

**Wichtig:** Zugangsdaten, API-Schlüssel und andere Geheimnisse dürfen nicht in das öffentliche GitHub-Repository hochgeladen werden.
---

## Backend und Hosting

Das Backend befindet sich im Ordner `backend/`. Es verwendet FastAPI, SQLAlchemy und eine MariaDB-/MySQL-Datenbank. Die produktive API ist separat auf Uberspace eingerichtet.

Die Datei `backend/database.py` enthält derzeit eine Uberspace-spezifische Datenbankverbindung. Außerdem liegt im Repository keine vollständige, festgeschriebene lokale Dependency-Datei wie `requirements.txt` oder eine lokale Beispielkonfiguration für alle Umgebungsvariablen. Deshalb ist das Backend nicht mit einem einzelnen Installationsbefehl lokal startbereit.

Für einen lokalen Backend-Betrieb müssen Datenbankverbindung, Python-Abhängigkeiten und Umgebungsvariablen zunächst passend zur eigenen Entwicklungsumgebung eingerichtet werden.

### Wichtige Konfiguration

Geheimnisse und Zugangsdaten gehören ausschließlich in die Serverkonfiguration bzw. eine lokale `.env`-Datei, niemals in das öffentliche Repository. Dazu gehören insbesondere:

- Datenbank-Zugangsdaten
- `SECRET_KEY`
- PayPal-Zugangsdaten und Webhook-ID
- `BREVO_API_KEY`

Die produktive API-Adresse wird im Frontend verwendet:

```text
https://casalivr.uber.space/blumenwelt-api
```

---

## Hinweis zum Kundenkonto

Die Kundenkonto-Oberfläche und die zugehörigen Backend-Dateien einschließlich Datenbankmigration sind im Repository enthalten. **Die Kundenkonto-Backend-Erweiterung ist derzeit jedoch noch nicht produktiv aktiviert:** Sie wurde laut Integrationsdokumentation noch nicht auf Uberspace ausgerollt und die Datenbankmigration wurde dort noch nicht ausgeführt.

Das Kundenkonto darf deshalb nicht als bereits vollständig produktiv verfügbar dargestellt werden. Vor einer Live-Aktivierung sind ein geprüftes Datenbank-Backup, die vorgesehene additive Migration und vollständige Funktionstests erforderlich. Bestehende Gastbestellungen und die getrennte Admin-Authentifizierung müssen dabei erhalten bleiben.

Weitere technische Informationen: [backend/KUNDENKONTO_INTEGRATION.md](backend/KUNDENKONTO_INTEGRATION.md).

---

## Sicherheit

- Keine Passwörter, API-Schlüssel oder Datenbank-Zugangsdaten committen.
- Die Datei `.env` und lokale Geheimnisdateien nicht veröffentlichen.
- Admin- und Kunden-Authentifizierung getrennt halten.
- Datenbankänderungen erst nach einem geprüften Backup durchführen.
- Änderungen am produktiven Backend vor dem Neustart testen.

---

## Projektstatus

Das Repository enthält das Frontend, die Admin-Oberfläche und den Python-Backend-Quellcode. Frontend und Backend werden getrennt veröffentlicht und betrieben. Änderungen am GitHub-Repository allein aktualisieren nicht automatisch die Backend-Dateien auf Uberspace.

---

**ROSEN & BLÄTTER** – Für schöne Momente und besondere Menschen.
