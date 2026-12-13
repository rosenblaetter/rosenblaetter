# ROSEN & BLÄTTER – Backend-Vertrag für Kundenkonten

Dieser Vertrag gehört zum Branch `feature/kundenkonto-entwurf`. Er beschreibt die API, die `konto.js` erwartet. Er ändert weder den Uberspace-Server noch die Datenbank.

## Grundregeln

- Kundenkonten sind freiwillig. `POST /bestellungen` muss weiterhin ohne Authorization-Header funktionieren.
- Admin-Authentifizierung bleibt unverändert: bestehender `/login`-Endpunkt, Admin-Token und `bw_admin_token` dürfen nicht für Kunden verwendet werden.
- Kunden erhalten ein separates JWT mit dem Claim `typ="kunde"` und dem vorhandenen `SECRET_KEY` (HS256). Admin-Tokens werden wegen des unterschiedlichen Claims nicht als Kunden-Tokens akzeptiert. Im Browser wird ausschließlich `bw_kunden_token` verwendet.
- Die Kunden-ID wird ausschließlich aus dem geprüften Kunden-Token gelesen, niemals aus einem vom Browser gesendeten `kunde_id`.
- Passwörter werden ausschließlich mit bcrypt (oder Argon2) gehasht gespeichert.
- Bestehende Bestellungen bleiben Gastbestellungen; `kunde_id` ist nullable. Keine vorhandene Bestellung wird nachträglich einem Kunden zugeordnet.
- PayPal-Routen, Bestandsabbuchung, Brevo-Bestellmails und Admin-Routen bleiben funktional unverändert.

## Von der Kontoseite verwendete Endpunkte

| Methode | Pfad | Zweck |
|---|---|---|
| POST | `/kunden/registrieren` | `vorname`, `nachname`, `email`, `telefon`, `passwort` entgegennehmen; Konto erstellen, Passwort sicher hashen |
| POST | `/kunden/login` | `email`, `passwort`; separates Kunden-JWT als `access_token` zurückgeben |
| GET | `/kunden/me` | eigenes Kundenprofil liefern |
| PATCH | `/kunden/me` | Name, Telefon, Straße, PLZ und Stadt ändern |
| GET | `/kunden/bestellungen` | ausschließlich Bestellungen mit der ID des angemeldeten Kunden liefern |
| POST | `/kunden/email-aenderung/anfordern` | `neue_email` annehmen und Bestätigungslink an diese Adresse senden |
| POST | `/kunden/email-aenderung/bestaetigen` | `token` prüfen und erst dann die E-Mail-Adresse ändern |

### Profil-Antwort

```json
{
  "kunde": {
    "id": 123,
    "vorname": "Vorname",
    "nachname": "Nachname",
    "email": "kunde@example.com",
    "telefon": "0123456789",
    "strasse": "Musterweg 1",
    "plz": "47169",
    "stadt": "Beispielstadt"
  }
}
```

### Bestellübersicht

```json
{
  "bestellungen": [
    {
      "bestellnummer": "BW-...",
      "erstellt_am": "2026-12-13T10:00:00",
      "bestellstatus": "neu",
      "zahlungsstatus": "paypal_offen",
      "gesamtbetrag": "23.98"
    }
  ]
}
```

Nur sichere Anzeigeinformationen zurückgeben; keine internen Zahlungsdaten, Tokens oder Daten anderer Kunden.

## Verknüpfung beim Checkout

Der bestehende `POST /bestellungen`-Aufruf sendet zusätzlich optional:

```
Authorization: Bearer <Kunden-JWT>
```

Ohne Token muss der bisherige Gastablauf exakt weiterlaufen. Ein ungültiges/abgelaufenes Kunden-Token darf einen ansonsten gültigen Gastkauf nicht verhindern: in diesem Fall Bestellung als Gast speichern. Ein gültiges Token verknüpft die neue Bestellung serverseitig mit dem Kunden. Der Browser darf keine Kunden-ID vorgeben.

Die Authorization-Änderung betrifft nur das Anlegen der Bestellung. Die bestehenden PayPal-Aufrufe werden nicht verändert.

## E-Mail-Änderung

- Die neue Adresse bleibt zunächst unverändert.
- Einen kryptografisch zufälligen, zeitlich begrenzten Einmal-Token erzeugen; nur dessen Hash speichern.
- Den Bestätigungslink auf `https://rosenblaetter.github.io/rosenblaetter/konto.html?email_token=...` richten.
- Erst nach erfolgreicher Prüfung und Einmalverbrauch des Tokens die neue E-Mail übernehmen.
- Vor Versand prüfen, dass die neue Adresse nicht bereits einem anderen Konto gehört.

## Datenbankmigration – erst nach Sicherung

1. Vollständiges MariaDB-Backup erstellen und Existenz/Größe prüfen.
2. Aktuelles Schema der Tabelle `bestellungen` prüfen.
3. Kundentabelle anlegen.
4. Nullable Spalte `bestellungen.kunde_id`, Index und Fremdschlüssel ergänzen.
5. Keine bestehenden Datensätze löschen oder ändern.

`Base.metadata.create_all()` allein ergänzt keine Spalten in einer bereits existierenden Tabelle. Deshalb liegt im Backend-Ordner `migration_kundenkonto.py` ein additiver Trockenlauf mit gesonderter `--apply --backup-confirmed`-Freigabe. Er legt die Kundentabelle an und ergänzt `kunde_id`, Index und Fremdschlüssel; bestehende Bestellungen bleiben mit `kunde_id=NULL` Gastbestellungen. Die Migration wurde nicht ausgeführt.

## Abnahmetests

- Gastbestellung ohne Kunden-Token funktioniert wie bisher.
- Registrierung, Login und Logout funktionieren.
- Kunden A sieht ausschließlich Bestellungen von A; Kunden B sieht ausschließlich Bestellungen von B.
- Ein manipuliertes oder abgelaufenes Token liefert keine fremden Bestellungen.
- Profiländerung verändert keine Bestellhistorie.
- Neue E-Mail wird erst nach Bestätigung aktiv.
- Admin-Login und Admin-Dashboard funktionieren unverändert.
- PayPal Sandbox: Bestellung anlegen, bezahlen, Rückkehr und Webhook prüfen.
- Bestandsabbuchung und Brevo-Mails für Gast- und Kundenbestellungen prüfen.
