
// ========================================
// BLUMENWELT – WARENKORB
// ========================================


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


// Warenkorb aus localStorage laden
function holeWarenkorb() {
    return JSON.parse(localStorage.getItem(blumenweltWarenkorbSpeicherKey())) || [];
}

// Warenkorb speichern
function speichereWarenkorb(warenkorb) {
    localStorage.setItem(blumenweltWarenkorbSpeicherKey(), JSON.stringify(warenkorb));
    window.dispatchEvent(new CustomEvent("blumenwelt-warenkorb-geaendert"));
    aktualisiereWarenkorbAnzeige();
}



function aktualisiereWarenkorbAnzeige() {
    const warenkorb = holeWarenkorb();

    const gesamtMenge = warenkorb.reduce(
        (summe, artikel) => summe + artikel.menge,
        0
    );

    const desktopAnzeige = document.getElementById("warenkorbAnzahl");
    const mobilAnzeige = document.getElementById("warenkorbAnzahlMobile");

    if (desktopAnzeige) {
        desktopAnzeige.textContent = gesamtMenge;
    }

    if (mobilAnzeige) {
        mobilAnzeige.textContent = gesamtMenge;
    }
}


// Produkt hinzufügen
function produktHinzufuegen(produkt) {
    const warenkorb = holeWarenkorb();

    const vorhanden = warenkorb.find(
        artikel => artikel.id === produkt.id
    );

    if (vorhanden) {
        if (vorhanden.menge < produkt.lagerbestand) {
            vorhanden.menge++;
        } else {
            alert("Die gewünschte Menge ist nicht mehr verfügbar.");
            return;
        }
    } else {
        warenkorb.push({
            id: produkt.id,
            name: produkt.name,
            preis: Number(produkt.preis),
            bild_url: produkt.bild_url,
            lagerbestand: produkt.lagerbestand,
            menge: 1
        });
    }

    speichereWarenkorb(warenkorb);

    alert("Produkt wurde in den Warenkorb gelegt.");
}

// Menge verändern
function mengeAendern(id, aenderung) {
    const warenkorb = holeWarenkorb();

    const artikel = warenkorb.find(
        produkt => produkt.id === id
    );

    if (!artikel) return;

    const neueMenge = artikel.menge + aenderung;

    if (neueMenge <= 0) {
        artikelEntfernen(id);
        return;
    }

    if (neueMenge > artikel.lagerbestand) {
        alert("Diese Menge ist nicht mehr verfügbar.");
        return;
    }

    artikel.menge = neueMenge;

    speichereWarenkorb(warenkorb);
    zeigeWarenkorb();
}

// Produkt entfernen
function artikelEntfernen(id) {
    const warenkorb = holeWarenkorb();

    const neuerWarenkorb = warenkorb.filter(
        artikel => artikel.id !== id
    );

    speichereWarenkorb(neuerWarenkorb);
    zeigeWarenkorb();
}

// Warenkorb anzeigen
function zeigeWarenkorb() {
    const container = document.getElementById("warenkorbInhalt");
    const summeContainer = document.getElementById("warenkorbSumme");

    if (!container || !summeContainer) return;

    const warenkorb = holeWarenkorb();

    container.replaceChildren();
    summeContainer.replaceChildren();

    if (warenkorb.length === 0) {
        const meldung = document.createElement("p");
        meldung.textContent = "Ihr Warenkorb ist noch leer.";

        container.appendChild(meldung);
        return;
    }

    let gesamtbetrag = 0;

    warenkorb.forEach(artikel => {
        const artikelSumme = artikel.preis * artikel.menge;
        gesamtbetrag += artikelSumme;

        const zeile = document.createElement("div");
        zeile.className = "warenkorb-artikel";


        
        // Produktbild
        const bild = document.createElement("img");

        if (artikel.bild_url) {
            if (artikel.bild_url.startsWith("http")) {
                bild.src = artikel.bild_url;
            } else if (artikel.bild_url.startsWith("/blumenwelt-api/")) {
                bild.src = `https://casalivr.uber.space${artikel.bild_url}`;
            } else {
                bild.src = `https://casalivr.uber.space/blumenwelt-api${artikel.bild_url.startsWith("/") ? "" : "/"}${artikel.bild_url}`;
            }
        }

        bild.alt = artikel.name;
        bild.className = "warenkorb-bild";
        bild.loading = "lazy";

        // Produktinformationen
        const details = document.createElement("div");
        details.className = "warenkorb-details";

        const name = document.createElement("h3");
        name.textContent = artikel.name;

        const preis = document.createElement("p");
        preis.textContent = `${artikel.preis.toFixed(2).replace(".", ",")} € pro Stück`;

        details.append(name, preis);



        const menge = document.createElement("div");
        menge.className = "warenkorb-menge";

        const minus = document.createElement("button");
        minus.type = "button";
        minus.textContent = "−";
        minus.addEventListener("click", () => mengeAendern(artikel.id, -1));

        const anzahl = document.createElement("span");
        anzahl.textContent = artikel.menge;

        const plus = document.createElement("button");
        plus.type = "button";
        plus.textContent = "+";
        plus.addEventListener("click", () => mengeAendern(artikel.id, 1));

        menge.append(minus, anzahl, plus);

        const zwischensumme = document.createElement("strong");
        zwischensumme.textContent = `${artikelSumme.toFixed(2).replace(".", ",")} €`;

        const entfernen = document.createElement("button");
        entfernen.type = "button";
        entfernen.textContent = "Entfernen";
        entfernen.addEventListener("click", () => artikelEntfernen(artikel.id));

        zeile.append(bild, details, menge, zwischensumme, entfernen);

        container.appendChild(zeile);
    });

    const gesamt = document.createElement("h3");
    gesamt.textContent = `Gesamtsumme: ${gesamtbetrag.toFixed(2).replace(".", ",")} €`;

    summeContainer.appendChild(gesamt);
}





function zeigeCheckoutWarenkorb() {
    const container = document.getElementById("checkoutWarenkorb");
    const gesamtContainer = document.getElementById("checkoutGesamt");

    if (!container || !gesamtContainer) return;

    const warenkorb = holeWarenkorb();

    container.replaceChildren();
    gesamtContainer.replaceChildren();

    if (warenkorb.length === 0) {
        const meldung = document.createElement("p");
        meldung.textContent = "Ihr Warenkorb ist noch leer.";
        container.appendChild(meldung);

        const link = document.createElement("a");
        link.href = "index.html#sortiment";
        link.textContent = "Jetzt Blumen entdecken";
        link.className = "text-link";
        container.appendChild(link);
        return;
    }

    let gesamtbetrag = 0;

    warenkorb.forEach(artikel => {
        const zeile = document.createElement("div");
        zeile.className = "checkout-produkt";

        // Produktbild
        const bild = document.createElement("img");

        if (artikel.bild_url) {
            if (artikel.bild_url.startsWith("http")) {
                bild.src = artikel.bild_url;
            } else if (artikel.bild_url.startsWith("/blumenwelt-api/")) {
                bild.src = `https://casalivr.uber.space${artikel.bild_url}`;
            } else {
                bild.src = `https://casalivr.uber.space/blumenwelt-api${artikel.bild_url.startsWith("/") ? "" : "/"}${artikel.bild_url}`;
            }
        }

        bild.alt = artikel.name;
        bild.className = "checkout-produktbild";
        bild.loading = "lazy";

        // Produktinformationen
        const details = document.createElement("div");
        details.className = "checkout-produktdetails";

        const name = document.createElement("strong");
        name.textContent = artikel.name;

        const menge = document.createElement("p");
        menge.textContent = `Menge: ${artikel.menge}`;

        details.append(name, menge);

        // Preis
        const betrag = artikel.preis * artikel.menge;
        gesamtbetrag += betrag;

        const preis = document.createElement("strong");
        preis.className = "checkout-produktpreis";
        preis.textContent = `${betrag.toFixed(2).replace(".", ",")} €`;

        zeile.append(bild, details, preis);
        container.appendChild(zeile);
    });

    

    const gesamt = document.createElement("div");
    gesamt.className = "checkout-gesamtzeile";

    const bezeichnung = document.createElement("span");
    bezeichnung.textContent = "Gesamtsumme";

    const betrag = document.createElement("strong");
    betrag.textContent = `${gesamtbetrag.toFixed(2).replace(".", ",")} €`;

    gesamt.append(bezeichnung, betrag);
    gesamtContainer.appendChild(gesamt);
    }




document.addEventListener("DOMContentLoaded", () => {
    zeigeWarenkorb();
    zeigeCheckoutWarenkorb();
    aktualisiereWarenkorbAnzeige();
});

window.addEventListener("storage", (event) => {
    if (!event.key || event.key.startsWith("blumenwelt_warenkorb_")) aktualisiereWarenkorbAnzeige();
});
window.addEventListener("bw-kunden-auth-changed", () => {
    aktualisiereWarenkorbAnzeige();
    zeigeWarenkorb();
});


