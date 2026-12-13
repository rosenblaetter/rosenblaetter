# Backend-Integration Kundenkonto – nur Entwurf

Diese Dateien sind ein vorbereiteter Backend-Baustein für das Uberspace-Backend. Sie wurden **nicht** auf Uberspace ausgeführt oder bereitgestellt. Vor der Aktivierung müssen sie mit der dort laufenden Version von `main.py`, `models.py` und `database.py` abgeglichen werden.

## 1. Neue Router-Datei

`kundenkonto_router.py` in dasselbe Backend-Verzeichnis wie `main.py`, `models.py` und `database.py` legen.

Der Router verwendet:
- `database.get_db`
- `models.Kunde` und `models.Bestellung`
- vorhandene Pakete `fastapi`, `sqlalchemy`, `python-jose`, `bcrypt`, `python-dotenv`, `requests`

Der Kunden-Token verwendet denselben vorhandenen `SECRET_KEY`, enthält aber zwingend den Claim `typ="kunde"`. Der vorhandene Admin-Token und `bw_admin_token` werden nicht ersetzt oder verändert. Kunden-Tokens werden im Frontend separat als `bw_kunden_token` gespeichert.

## 2. Modell-Ergänzungen

Die Tabelle `kunden` muss folgende Felder besitzen:
- `id` (Primärschlüssel)
- `vorname`, `nachname`
- `email` (unique und indexiert)
- `passwort_hash`
- optionale Felder `telefon`, `strasse`, `plz`, `stadt`
- `aktiv`, `erstellt_am`
- für die bestätigungspflichtige E-Mail-Änderung zusätzlich:
  - `email_aenderung_token_hash: String(64), nullable=True, unique=True`
  - `email_aenderung_neu: String(320), nullable=True`
  - `email_aenderung_gueltig_bis: DateTime, nullable=True`

Die bestehende Tabelle `bestellungen` braucht `kunde_id` als nullable Foreign Key auf `kunden.id`. Nullable ist zwingend, damit Gastbestellungen weiter möglich sind.

Falls die Spalten in `Kunde` noch fehlen, diese vor dem Start in `models.py` ergänzen. `Base.metadata.create_all()` muss ausgeführt werden, nachdem alle Modelle – einschließlich `Kunde` – importiert wurden. `create_all()` ergänzt jedoch keine Spalten einer bereits existierenden Tabelle.

## 3. main.py anbinden

Nach dem Erstellen der FastAPI-App und vor dem Start die Router-Imports ergänzen:

```python
from kundenkonto_router import (
    router as kundenkonto_router,
    kunden_oauth2,
    optionaler_kunde_id,
)

app.include_router(kundenkonto_router)
```

Der Import von `Kunde` muss außerdem vor `Base.metadata.create_all(bind=engine)` erfolgen, damit SQLAlchemy die neue Kundentabelle kennt.

### Bestehende Route POST /bestellungen

Nur die bestehende Funktion zur Anlage einer neuen Bestellung ergänzen. Die genaue Position hängt von der aktuellen Signatur in der Uberspace-`main.py` ab:

```python
token: str | None = Depends(kunden_oauth2)
```

Vor dem Erzeugen des Bestellobjekts:

```python
kunde_id = optionaler_kunde_id(token, db)
```

Beim Erzeugen des vorhandenen `Bestellung`-Objekts:

```python
kunde_id=kunde_id
```

Wichtig:
- `kunde_id` niemals aus dem JSON-Request des Browsers übernehmen.
- Ohne Token bleibt `kunde_id=None`: normale Gastbestellung.
- Ungültiger oder abgelaufener Kunden-Token wird beim optionalen Checkout als Gast behandelt und darf die Bestellung nicht blockieren.
- Bei gültigem Kunden-Token wird die neue Bestellung serverseitig dem Kunden zugeordnet.
- Die vorhandene PayPal-Erstellung, PayPal-Capture, Webhook-, Bestands- und Brevo-Bestelllogik nicht ändern.

## 4. MariaDB-Migration

**Nicht ausführen, bevor ein geprüftes vollständiges Datenbank-Backup vorliegt.** Vorher die echte Tabelle und Spalten prüfen:

```sql
SHOW TABLES LIKE 'kunden';
SHOW COLUMNS FROM bestellungen;
SHOW CREATE TABLE bestellungen;
```

Zuerst muss die neue Tabelle `kunden` durch SQLAlchemy mit dem vollständigen `Kunde`-Modell angelegt sein. Danach nur dann, wenn `kunde_id` tatsächlich fehlt:

```sql
ALTER TABLE bestellungen
  ADD COLUMN kunde_id INT NULL,
  ADD INDEX ix_bestellungen_kunde_id (kunde_id),
  ADD CONSTRAINT fk_bestellungen_kunde_id
    FOREIGN KEY (kunde_id) REFERENCES kunden(id);
```

Wenn die Kundentabelle bereits existiert, müssen die drei E-Mail-Änderungsspalten ebenfalls geprüft und – falls fehlend – nach Backup ergänzt werden. Keine vorhandene Bestellung wird nachträglich zugeordnet. Keine Tabelle leeren oder löschen.

## 5. Umgebungsvariablen

Der Router nutzt die bereits vorhandenen Werte:
- `SECRET_KEY`
- `BREVO_API_KEY`
- `BREVO_SENDER_EMAIL`
- optional `BREVO_SENDER_NAME`

Optional:
- `KUNDEN_TOKEN_MINUTES=720`
- `KUNDEN_EMAIL_TOKEN_MINUTES=30`
- `KUNDENKONTO_URL=https://rosenblaetter.github.io/rosenblaetter/konto.html`

Keine Zugangsdaten oder Schlüssel in GitHub eintragen.

## 6. Tests vor Live-Freigabe

1. Python-Syntaxprüfung der Backend-Dateien.
2. Registrierung und Login.
3. Gastbestellung ohne Token.
4. Kundenbestellung mit gültigem Token.
5. Checkout mit ungültigem Token muss als Gast weiterlaufen.
6. Zwei Kunden dürfen gegenseitig keine Bestellungen sehen.
7. Profiländerung darf keine E-Mail-Adresse ändern.
8. E-Mail-Adresse bleibt bis zum Bestätigungslink unverändert.
9. Einmal verwendeter oder abgelaufener Bestätigungslink wird abgewiesen.
10. Admin-Login, Admin-Dashboard, PayPal Sandbox, Lagerabbuchung und bestehende Brevo-Bestellmails unverändert testen.
