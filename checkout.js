
document.addEventListener("DOMContentLoaded", async () => {
    const formular = document.getElementById("checkoutForm");
    if (!formular) return;

    const API_URL = "https://casalivr.uber.space/blumenwelt-api";
    
// Warenkorb je Kundenkonto trennen; Gäste erhalten einen eigenen Warenkorb.
function blumenweltWarenkorbSpeicherKey() {
    const token = localStorage.getItem("bw_kunden_token");
    if (!token) return "blumenwelt_warenkorb_gast";
    try {
        const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
        if (payload && payload.sub !== undefined && payload.sub !== null) {
            return "blumenwelt_warenkorb_kunde_" + String(payload.sub);
        }
    } catch (error) {
        // Ungültige/alte Tokens bekommen einen eigenen Speicher statt den Gastkorb zu teilen.
    }
    return "blumenwelt_warenkorb_token_" + encodeURIComponent(token);
}

    const PENDING_ORDER_KEY = "bw_paypal_bestellnummer";
    const KUNDEN_TOKEN_KEY = "bw_kunden_token";

    const email = document.getElementById("email");
    const telefon = document.getElementById("telefon");
    const plz = document.getElementById("plz");
    const kundenname = document.getElementById("kundenname");
    const submitButton = document.getElementById("checkoutSubmit");

    // ========================================
    // HILFSFUNKTION: API-ANTWORT AUSLESEN
    // ========================================

        // Kundenprofil optional in den Checkout übernehmen.
    async function ladeKundenprofilFuerCheckout() {
        const kundenToken = localStorage.getItem(KUNDEN_TOKEN_KEY);
        if (!kundenToken) return;

        try {
            const antwort = await fetch(`${API_URL}/kunden/me`, {
                headers: {
                    "Accept": "application/json",
                    "Authorization": "Bearer " + kundenToken
                }
            });
            if (!antwort.ok) return;

            const daten = await antwort.json();
            const kunde = daten.kunde || daten;
            const felder = {
                kundenname: kunde.kundenname || kunde.name || [kunde.vorname, kunde.nachname].filter(Boolean).join(" "),
                email: kunde.email,
                telefon: kunde.telefon,
                strasse: kunde.strasse,
                plz: kunde.plz,
                stadt: kunde.stadt
            };

            Object.entries(felder).forEach(([id, wert]) => {
                const feld = document.getElementById(id);
                if (feld && !feld.value.trim() && wert) feld.value = wert;
            });

            const hinweis = document.createElement("p");
            hinweis.className = "checkout-required";
            hinweis.textContent = "Ihre gespeicherten Kontaktdaten wurden übernommen. Sie können diese Bestellung bei Bedarf ändern.";
            formular.prepend(hinweis);
        } catch (fehler) {
            // Kundenkonto ist freiwillig: Ein Profilfehler blockiert den Gast-Checkout nicht.
            console.warn("Kundenprofil konnte nicht geladen werden:", fehler);
        }
    }

async function leseAntwort(antwort, fehlermeldung) {
        let daten = {};

        try {
            daten = await antwort.json();
        } catch {
            // Keine lesbare JSON-Antwort erhalten
        }

        if (!antwort.ok) {
            throw new Error(
                daten.detail || daten.nachricht || fehlermeldung
            );
        }

        return daten;
    }

    // ========================================
    // TELEFONNUMMER PRÜFEN
    // ========================================

    function pruefeTelefon() {
        const ziffern = telefon.value.replace(/\D/g, "");

        telefon.setCustomValidity(
            ziffern.length < 7 || ziffern.length > 15
                ? "Bitte geben Sie eine gültige Telefonnummer mit 7 bis 15 Ziffern ein."
                : ""
        );
    }

    // ========================================
    // E-MAIL PRÜFEN
    // ========================================

    function pruefeEmail() {
        const muster = /^[^\s@]+@[^\s@]+\.[a-zA-Z]{2,}$/;

        email.setCustomValidity(
            !muster.test(email.value.trim())
                ? "Bitte geben Sie eine gültige E-Mail-Adresse ein."
                : ""
        );
    }

    // ========================================
    // POSTLEITZAHL PRÜFEN
    // ========================================

    function pruefePlz() {
        plz.setCustomValidity(
            !/^\d{5}$/.test(plz.value.trim())
                ? "Die Postleitzahl muss genau 5 Ziffern enthalten."
                : ""
        );
    }

    // ========================================
    // NAME PRÜFEN
    // ========================================

    function pruefeName() {
        kundenname.setCustomValidity(
            kundenname.value.trim().length < 3
                ? "Bitte geben Sie Ihren vollständigen Namen ein."
                : ""
        );
    }

    email.addEventListener("input", pruefeEmail);
    telefon.addEventListener("input", pruefeTelefon);
    plz.addEventListener("input", pruefePlz);
    kundenname.addEventListener("input", pruefeName);

    // ========================================
    // PAYPAL-ZAHLUNG STARTEN
    // ========================================

    async function startePayPal(bestellnummer) {
        const antwort = await fetch(
            `${API_URL}/bestellungen/${encodeURIComponent(bestellnummer)}/paypal`,
            {
                method: "POST",
                headers: {
                    "Accept": "application/json"
                }
            }
        );

        const daten = await leseAntwort(
            antwort,
            "Die PayPal-Zahlung konnte nicht gestartet werden."
        );

        if (!daten.freigabe_url) {
            throw new Error("PayPal hat keinen Zahlungslink geliefert.");
        }

        // Nur echte PayPal-Adressen zulassen
        const paypalUrl = new URL(daten.freigabe_url);

        if (
            paypalUrl.protocol !== "https:" ||
            !(
                paypalUrl.hostname === "paypal.com" ||
                paypalUrl.hostname.endsWith(".paypal.com")
            )
        ) {
            throw new Error("Die PayPal-Adresse ist ungültig.");
        }

        // Weiterleitung zu PayPal
        window.location.assign(paypalUrl.href);
    }

    // ========================================
    // PAYPAL-RÜCKKEHR VERARBEITEN
    // ========================================

    async function verarbeitePayPalRueckkehr() {
        const url = new URL(window.location.href);
        const paypalStatus = url.searchParams.get("paypal");

        if (paypalStatus === "cancel") {
            window.history.replaceState(
                {},
                document.title,
                window.location.pathname + window.location.hash
            );

            alert(
                "Die PayPal-Zahlung wurde abgebrochen.\n\n" +
                "Ihr Warenkorb bleibt erhalten. Sie können es erneut versuchen."
            );

            return;
        }

        if (paypalStatus !== "success") return;

        const token = url.searchParams.get("token");
        const bestellnummer = sessionStorage.getItem(PENDING_ORDER_KEY);

        if (!token || !bestellnummer) {
            alert(
                "Die PayPal-Rückkehr konnte nicht eindeutig zugeordnet werden.\n\n" +
                "Bitte wenden Sie sich an ROSEN & BLÄTTER."
            );
            return;
        }

        submitButton.disabled = true;
        submitButton.textContent = "PayPal-Zahlung wird bestätigt...";

        try {
            const antwort = await fetch(
                `${API_URL}/bestellungen/${encodeURIComponent(bestellnummer)}/paypal/capture?token=${encodeURIComponent(token)}`,
                {
                    method: "POST",
                    headers: {
                        "Accept": "application/json"
                    }
                }
            );

            const daten = await leseAntwort(
                antwort,
                "Die PayPal-Zahlung konnte nicht bestätigt werden."
            );

            if (
                daten.zahlungsstatus !== "bezahlt" ||
                daten.bestellnummer !== bestellnummer
            ) {
                throw new Error(
                    "Die Zahlung wurde vom Backend nicht eindeutig bestätigt."
                );
            }

            // Bestelldaten für die Danke-Seite speichern
            sessionStorage.setItem(
                "bw_letzte_bestellung",
                JSON.stringify({
                    bestellnummer: daten.bestellnummer,
                    betrag: daten.betrag
                })
            );

            // Warenkorb erst nach bestätigter Zahlung löschen
            localStorage.removeItem(blumenweltWarenkorbSpeicherKey());
            window.dispatchEvent(new CustomEvent("blumenwelt-warenkorb-geaendert"));
            sessionStorage.removeItem(PENDING_ORDER_KEY);

            // Zur Danke-Seite weiterleiten
            window.location.replace("danke.html");
            return;

        } catch (fehler) {
            console.error("Fehler beim PayPal-Capture:", fehler);

            submitButton.disabled = false;
            submitButton.textContent = "Zahlung erneut prüfen";

            alert(
                fehler.message +
                "\n\nIhr Warenkorb wurde vorsichtshalber nicht gelöscht. " +
                "Bitte versuchen Sie es erneut oder wenden Sie sich an Blumenwelt."
            );
        }
    }

    // ========================================
    // BESTELLFORMULAR ABSENDEN
    // ========================================

    formular.addEventListener("submit", async (event) => {
        event.preventDefault();

        pruefeName();
        pruefeEmail();
        pruefeTelefon();
        pruefePlz();

        if (!formular.reportValidity()) return;

        const warenkorb = JSON.parse(
            localStorage.getItem(blumenweltWarenkorbSpeicherKey()) || "[]"
        );

        if (!warenkorb.length) {
            alert("Ihr Warenkorb ist leer.");
            window.location.href = "warenkorb.html";
            return;
        }

        submitButton.disabled = true;
        submitButton.textContent = "Bestellung wird übertragen...";

        try {
            let bestellnummer = sessionStorage.getItem(PENDING_ORDER_KEY);

            // Nur eine neue Bestellung anlegen,
            // wenn noch keine offene Bestellung gespeichert ist.
            if (!bestellnummer) {
                const positionen = warenkorb.map(artikel => ({
                    produkt_id: Number(artikel.id),
                    menge: Number(artikel.menge)
                }));

                const bestellung = {
                    kundenname: kundenname.value.trim(),
                    email: email.value.trim(),
                    telefon: telefon.value.trim(),
                    strasse: document.getElementById("strasse").value.trim(),
                    plz: plz.value.trim(),
                    stadt: document.getElementById("stadt").value.trim(),
                    lieferhinweis:
                        document.getElementById("lieferhinweis").value.trim() || null,
                    positionen: positionen
                };

                // Ein Kundenkonto ist freiwillig: Ohne Token bleibt der Gast-Checkout unverändert.
                const kundenToken = localStorage.getItem("bw_kunden_token");
                const bestellHeaders = {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                };
                if (kundenToken) {
                    bestellHeaders.Authorization = "Bearer " + kundenToken;
                }

                const antwort = await fetch(`${API_URL}/bestellungen`, {
                    method: "POST",
                    headers: bestellHeaders,
                    body: JSON.stringify(bestellung)
                });

                const daten = await leseAntwort(
                    antwort,
                    "Die Bestellung konnte nicht angelegt werden."
                );

                if (!daten.bestellnummer) {
                    throw new Error("Das Backend hat keine Bestellnummer geliefert.");
                }

                bestellnummer = daten.bestellnummer;

                // Bestellnummer vor der PayPal-Weiterleitung speichern
                sessionStorage.setItem(
                    PENDING_ORDER_KEY,
                    bestellnummer
                );
            }

            submitButton.textContent = "Weiterleitung zu PayPal...";

            // PayPal-Zahlung erstellen und Kunden weiterleiten
            await startePayPal(bestellnummer);

        } catch (fehler) {
            console.error("Checkout-Fehler:", fehler);

            alert(
                fehler.message +
                "\n\nIhre Bestellung bleibt gegebenenfalls offen. " +
                "Bitte versuchen Sie es erneut."
            );

            submitButton.disabled = false;
            submitButton.textContent = "Weiter zu PayPal →";
        }
    });

    // ========================================
    // PRÜFEN, OB KUNDE VON PAYPAL ZURÜCKKOMMT
    // ========================================

    // Bestehende PayPal-Rückkehr sofort bearbeiten; Profilabruf ist optional.
    await verarbeitePayPalRueckkehr();

    await ladeKundenprofilFuerCheckout();
});
