# Kundenkonto – Integrations- und Freigabeplan

## Aktueller Stand im GitHub-Branch

Die Integration ist im Branch `feature/kundenkonto-entwurf` vorbereitet:

- `main.py` importiert das Kundenmodell vor `Base.metadata.create_all()`, bindet den Router ein und ordnet neue Bestellungen bei gültigem Kunden-Token serverseitig zu.
- `models.py` enthält `Kunde`, die nullable Beziehung `Bestellung.kunde_id` und die Felder für die bestätigungspflichtige E-Mail-Änderung.
- `kundenkonto_router.py` enthält Registrierung, Login, Profil, eigene Bestellungen und E-Mail-Änderung.
- `migration_kundenkonto.py` ist ein additiver, standardmäßig nur lesender Trockenlauf für die MariaDB-Struktur.
- Das Frontend sendet einen Kunden-Token nur optional bei der Bestellerstellung. PayPal-Endpunkte erhalten keine neuen Kunden-Authentifizierungsanforderungen.

**Nicht auf Uberspace ausgeführt. Nicht in Produktion bereitgestellt. Keine Datenbank geändert.**

## 1. Sicherheitsgrenzen

- Kunden-Tokens verwenden den vorhandenen `SECRET_KEY`, den Claim `typ="kunde"` und HS256.
- Admin-Token, Admin-Login und `bw_admin_token` bleiben getrennt und unverändert.
- `bw_kunden_token` ist ein eigener Frontend-Schlüssel.
- `kunde_id` wird ausschließlich serverseitig aus einem gültigen Token ermittelt. Ein Browser darf keine Kunden-ID vorgeben.
- Ohne gültigen Kunden-Token bleibt der Checkout eine Gastbestellung.
- E-Mail-Adressen werden erst nach Bestätigung des Links auf die neue Adresse geändert.
- Die Bestätigungs-E-Mail verwendet Brevo über die Python-Standardbibliothek; es wird kein zusätzliches `requests`-Paket vorausgesetzt.

## 2. Wichtiger Datenbankhinweis

`Base.metadata.create_all()` kann die neue Tabelle `kunden` anlegen, ergänzt aber **keine Spalte** in einer bereits bestehenden Tabelle `bestellungen`.

Die neue Backend-Version darf deshalb erst gestartet werden, wenn die additive Migration erfolgreich abgeschlossen ist. Andernfalls könnte die Bestellroute wegen der noch fehlenden Spalte `kunde_id` scheitern – auch bei Gastbestellungen.

Die Migration:
- legt nur die neue Tabelle `kunden` an, falls sie fehlt;
- ergänzt `bestellungen.kunde_id` als nullable Integer;
- ergänzt den Index und den Foreign Key;
- löscht oder ändert keine bestehenden Bestellungen;
- ordnet alte Bestellungen keinem Kunden zu.

## 3. Sicherer Ablauf auf Uberspace – erst nach ausdrücklicher Live-Freigabe

Noch nicht ausführen. Zuerst muss ein vollständiges Datenbank-Backup erstellt und seine Existenz/Größe geprüft werden.

Backup-Befehl:

```bash
mariadb-dump casalivr_blumenwelt > ~/blumenwelt-vor-kundenkonto.sql
ls -lh ~/blumenwelt-vor-kundenkonto.sql
```

Danach die neuen Backend-Dateien übertragen und zunächst den Trockenlauf ausführen:

```bash
cd ~/blumenwelt-api
python migration_kundenkonto.py
```

Der Trockenlauf nimmt keine Änderungen vor. Erst nach geprüftem Backup und Kontrolle der angezeigten Aktionen wäre die additive Migration mit folgender ausdrücklicher Bestätigung auszuführen:

```bash
python migration_kundenkonto.py --apply --backup-confirmed
```

Anschließend die Backend-Dateien bereitstellen und den Dienst neu starten. Dieser Schritt ist noch nicht erfolgt.

## 4. Brevo-Konfiguration

Der Router nutzt:
- `SECRET_KEY`
- `BREVO_API_KEY`
- optional `BREVO_SENDER_EMAIL` (Fallback auf den im bestehenden `main.py` verwendeten Absender)
- optional `BREVO_SENDER_NAME`

Weitere optionale Einstellungen:
- `KUNDEN_TOKEN_MINUTES=720`
- `KUNDEN_EMAIL_TOKEN_MINUTES=30`
- `KUNDENKONTO_URL=https://rosenblaetter.github.io/rosenblaetter/konto.html`

Keine Schlüssel oder Passwörter in GitHub speichern.

## 5. Prüfungen vor Live-Freigabe

1. Python-Syntaxprüfung der Backend-Dateien in der tatsächlichen Uberspace-Umgebung.
2. Migration-Trockenlauf und Prüfung der vorhandenen Tabellen.
3. Registrierung, Login und Logout.
4. Gastbestellung ohne Kunden-Token.
5. Kundenbestellung mit gültigem Token.
6. Ungültiger/abgelaufener Token: Checkout muss als Gast weiterlaufen.
7. Kunde A darf niemals Bestellungen von Kunde B sehen.
8. Profiländerung darf die E-Mail-Adresse nicht direkt ändern.
9. E-Mail-Adresse wird erst nach Bestätigungslink geändert.
10. Abgelaufener oder wiederverwendeter Bestätigungslink wird abgewiesen.
11. Admin-Login und Admin-Dashboard unverändert.
12. PayPal Sandbox, Lagerabbuchung und bestehende Brevo-Bestellmails unverändert.

## 6. Nicht vorgenommen

- Keine Änderungen an der produktiven Uberspace-Installation.
- Keine MariaDB-Migration ausgeführt.
- Keine bestehenden Bestellungen verändert oder nachträglich zugeordnet.
- Keine PayPal- oder Admin-Authentifizierung ersetzt.
- Kein Merge in `main` und keine Veröffentlichung der Website.
