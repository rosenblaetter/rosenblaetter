
const menuToggle = document.getElementById("menuToggle");
const mainNav = document.getElementById("mainNav");
const backToTop = document.getElementById("backToTop");
const languageToggle = document.getElementById("languageToggle");

// ========================================
// SPRACHEN: DEUTSCH, TÜRKISCH UND RUSSISCH
// ========================================

const translations = {
    de: {
        ".brand-sub": "ROSEN · BLUMEN · GESCHENKE",
        ".main-nav a[href='#top']": "Startseite",
        ".main-nav a[href='#sortiment']": "Unser Sortiment",
        ".main-nav a[href='#anlaesse']": "Für jeden Anlass",
        ".main-nav a[href='#ueber-uns']": "Über uns",
        ".main-nav a[href='#kontakt']": "Kontakt",

        ".hero-content .eyebrow": "Ein bisschen Freude für jeden Tag",
        ".hero-content h1": "Blumen sagen<br><em>mehr als Worte.</em>",
        ".hero-content p": "Entdecken Sie die Welt der Blumen und liebevollen Geschenkideen.",
        ".hero-content .button": "Unser Sortiment entdecken <span>→</span>",

        ".welcome .section-kicker": "Schön, dass Sie da sind",
        ".welcome h2": "Willkommen in der <span>WELT der ROSEN</span>",
        ".welcome-copy": "Ob als kleine Aufmerksamkeit, liebevolles Geschenk oder blumige Überraschung – Blumen bringen Freude in unser Leben. Schauen Sie bei uns vorbei und lassen Sie sich inspirieren.",

        ".products .section-kicker": "Mit Liebe ausgewählt",
        ".products h2": "Unser <span>Sortiment</span>",
        ".product-card:nth-child(1) h3": "Blumensträuße",
        ".product-card:nth-child(1) p": "Blumige Freude für jeden Tag.",
        ".product-card:nth-child(2) h3": "Blumen & Pflanzen",
        ".product-card:nth-child(2) p": "Frische Farben für Ihr Zuhause.",
        ".product-card:nth-child(3) h3": "Geschenkideen",
        ".product-card:nth-child(3) p": "Kleine Aufmerksamkeiten mit Herz.",
        ".small-note": "Unser Angebot kann je nach Saison und Verfügbarkeit variieren.",

        ".occasion .section-kicker": "Blumen, die Gefühle zeigen",
        ".occasion h2": "Für jeden Anlass<br><em>das Richtige.</em>",
        ".occasion-text p": "Ein Geburtstag, ein Dankeschön oder einfach ein lieber Gruß: Mit Blumen verschenken Sie Freude und sagen oft mehr als tausend Worte.",
        ".occasion .text-link": "Besuchen Sie uns <span>→</span>",

        ".about .section-kicker": "Ein Ort voller Blüten",
        ".about h2": "Rosen. Blumen. <span>Geschenke.</span>",
        ".about > p": "Wir freuen uns darauf, Sie in unserem Geschäft begrüßen zu dürfen. Kommen Sie vorbei, entdecken Sie unser Sortiment und finden Sie etwas Schönes für sich oder Ihre Liebsten.",
        ".about-stamp": "Mit Liebe<br><b>♥</b><br>für Sie",

        ".contact .section-kicker": "Wir freuen uns auf Ihren Besuch",
        ".contact-intro h2": "Besuchen Sie<br><em>uns!</em>",
        ".contact-intro p": "Schauen Sie in unserem Geschäft vorbei. Wir freuen uns auf Sie!",
        ".contact-item:nth-child(1) h3": "Unsere Adresse",
        ".contact-item:nth-child(1) p": "ROSEN & BLÄTTER<br>Musterstr. 1<br>47169 München",
        ".contact-item:nth-child(2) h3": "Öffnungszeiten",
        ".contact-item:nth-child(2) p": "Montag – Freitag: 09:00 – 18:00 Uhr<br>Samstag: 09:00 – 16:00 Uhr<br>Sonntag: 09:00 – 13:00 Uhr",
        ".map-button": "Route zu uns planen <span>↗</span>",

        ".footer > p:nth-of-type(1)": "ROSEN · BLUMEN · GESCHENKE",
        ".footer-bottom span:first-child": "© <span id='year'>" + new Date().getFullYear() + "</span> ROSEN & BLÄTTER. Alle Rechte vorbehalten.",
        ".footer-bottom span:last-child": "Mit Liebe gestaltet.",
        ".legal-hint": "Hinweis: Impressum und Datenschutzerklärung müssen vor Veröffentlichung ergänzt werden."
    },

    tr: {
        ".brand-sub": "Hediyeler ♥ Çiçekler ♥ Mutluluk",
        ".main-nav a[href='#top']": "Ana Sayfa",
        ".main-nav a[href='#sortiment']": "Ürünlerimiz",
        ".main-nav a[href='#anlaesse']": "Her Duruma Uygun",
        ".main-nav a[href='#ueber-uns']": "Hakkımızda",
        ".main-nav a[href='#kontakt']": "İletişim",

        ".hero-content .eyebrow": "Her güne biraz mutluluk",
        ".hero-content h1": "Çiçekler<br><em>kelimelerden fazlasını anlatır.</em>",
        ".hero-content p": "Çiçeklerin ve sevgiyle hazırlanmış hediye fikirlerinin dünyasını keşfedin.",
        ".hero-content .button": "Ürünlerimizi keşfedin <span>→</span>",

        ".welcome .section-kicker": "İyi ki geldiniz",
        ".welcome h2": "<span>ROSEN & BLÄTTER</span>'e hoş geldiniz",
        ".welcome-copy": "İster küçük bir jest, ister sevgi dolu bir hediye ya da çiçeklerle güzel bir sürpriz olsun – çiçekler hayatımıza mutluluk katar. Bizi ziyaret edin ve ilham alın.",

        ".products .section-kicker": "Sevgiyle seçildi",
        ".products h2": "<span>Ürünlerimiz</span>",
        ".product-card:nth-child(1) h3": "Çiçek Buketleri",
        ".product-card:nth-child(1) p": "Her gün için çiçeklerle mutluluk.",
        ".product-card:nth-child(2) h3": "Çiçekler ve Bitkiler",
        ".product-card:nth-child(2) p": "Eviniz için taze renkler.",
        ".product-card:nth-child(3) h3": "Hediye Fikirleri",
        ".product-card:nth-child(3) p": "Kalpten gelen küçük sürprizler.",
        ".small-note": "Ürünlerimiz mevsime ve stok durumuna göre değişiklik gösterebilir.",

        ".occasion .section-kicker": "Duyguları anlatan çiçekler",
        ".occasion h2": "Her özel gün için<br><em>doğru seçim.</em>",
        ".occasion-text p": "Bir doğum günü, teşekkür etmek ya da sadece sevgi dolu bir selam: Çiçeklerle mutluluk hediye eder, çoğu zaman binlerce kelimeden fazlasını anlatırsınız.",
        ".occasion .text-link": "Bizi ziyaret edin <span>→</span>",

        ".about .section-kicker": "Çiçeklerle dolu bir yer",
        ".about h2": "Çiçekler. Hediyeler. <span>Mutluluk.</span>",
        ".about > p": "Sizi mağazamızda ağırlamaktan mutluluk duyarız. Bizi ziyaret edin, ürünlerimizi keşfedin ve kendiniz ya da sevdikleriniz için güzel bir şey bulun.",
        ".about-stamp": "Sevgiyle<br><b>♥</b><br>sizin için",

        ".contact .section-kicker": "Ziyaretinizi bekliyoruz",
        ".contact-intro h2": "Bizi<br><em>ziyaret edin!</em>",
        ".contact-intro p": "Mağazamıza uğrayın. Sizi görmekten mutluluk duyarız!",
        ".contact-item:nth-child(1) h3": "Adresimiz",
        ".contact-item:nth-child(1) p": "ROSEN & BLÄTTER<br>Musterstr. 1<br>47169 München",
        ".contact-item:nth-child(2) h3": "Çalışma Saatleri",
        ".contact-item:nth-child(2) p": "Güncel çalışma saatlerimizi<br>doğrudan mağazamızdan öğrenebilirsiniz.",
        ".map-button": "Yol tarifi alın <span>↗</span>",

        ".footer > p:nth-of-type(1)": "Hediyeler ♥ Çiçekler ♥ Mutluluk",
        ".footer-bottom span:first-child": "© <span id='year'>" + new Date().getFullYear() + "</span> ROSEN & BLÄTTER. Tüm hakları saklıdır.",
        ".footer-bottom span:last-child": "Sevgiyle tasarlandı.",
        ".legal-hint": "Bilgi: Yasal bildirim ve gizlilik politikası yayınlanmadan önce eklenmelidir."
    },

    ru: {
        ".brand-sub": "Подарки ♥ Цветы ♥ Радость",
        ".main-nav a[href='#top']": "Главная",
        ".main-nav a[href='#sortiment']": "Наш ассортимент",
        ".main-nav a[href='#anlaesse']": "Для любого случая",
        ".main-nav a[href='#ueber-uns']": "О нас",
        ".main-nav a[href='#kontakt']": "Контакты",

        ".hero-content .eyebrow": "Немного радости на каждый день",
        ".hero-content h1": "Цветы говорят<br><em>больше, чем слова.</em>",
        ".hero-content p": "Откройте для себя мир цветов и душевных подарков.",
        ".hero-content .button": "Открыть наш ассортимент <span>→</span>",

        ".welcome .section-kicker": "Рады вас видеть",
        ".welcome h2": "Добро пожаловать в <span>ROSEN & BLÄTTER</span>",
        ".welcome-copy": "Будь то небольшой знак внимания, душевный подарок или цветочный сюрприз — цветы приносят радость в нашу жизнь. Заходите к нам и вдохновляйтесь.",

        ".products .section-kicker": "Выбрано с любовью",
        ".products h2": "Наш <span>ассортимент</span>",
        ".product-card:nth-child(1) h3": "Цветочные букеты",
        ".product-card:nth-child(1) p": "Цветочная радость на каждый день.",
        ".product-card:nth-child(2) h3": "Цветы и растения",
        ".product-card:nth-child(2) p": "Свежие краски для вашего дома.",
        ".product-card:nth-child(3) h3": "Идеи для подарков",
        ".product-card:nth-child(3) p": "Маленькие знаки внимания от всего сердца.",
        ".small-note": "Наш ассортимент может меняться в зависимости от сезона и наличия товаров.",

        ".occasion .section-kicker": "Цветы, которые выражают чувства",
        ".occasion h2": "Для каждого случая<br><em>найдётся подходящий букет.</em>",
        ".occasion-text p": "День рождения, благодарность или просто тёплое приветствие: даря цветы, вы дарите радость и часто говорите больше, чем тысяча слов.",
        ".occasion .text-link": "Посетите нас <span>→</span>",

        ".about .section-kicker": "Место, наполненное цветами",
        ".about h2": "Цветы. Подарки. <span>Радость.</span>",
        ".about > p": "Мы будем рады приветствовать вас в нашем магазине. Заходите, знакомьтесь с нашим ассортиментом и выбирайте что-нибудь прекрасное для себя или своих близких.",
        ".about-stamp": "С любовью<br><b>♥</b><br>для вас",

        ".contact .section-kicker": "Будем рады вашему визиту",
        ".contact-intro h2": "Приходите<br><em>к нам!</em>",
        ".contact-intro p": "Загляните в наш магазин. Мы будем рады вас видеть!",
        ".contact-item:nth-child(1) h3": "Наш адрес",
        ".contact-item:nth-child(1) p": "ROSEN & BLÄTTER<br>Musterstr. 1<br>47169 München",
        ".contact-item:nth-child(2) h3": "Часы работы",
        ".contact-item:nth-child(2) p": "Актуальное время работы<br>можно узнать непосредственно в магазине.",
        ".map-button": "Построить маршрут <span>↗</span>",

        ".footer > p:nth-of-type(1)": "Подарки ♥ Цветы ♥ Радость",
        ".footer-bottom span:first-child": "© <span id='year'>" + new Date().getFullYear() + "</span> ROSEN & BLÄTTER. Все права защищены.",
        ".footer-bottom span:last-child": "Создано с любовью.",
        ".legal-hint": "Примечание: Выходные данные и политика конфиденциальности должны быть добавлены до публикации."
    }
};


// ========================================
// SPRACHE EINSTELLEN
// ========================================

function setLanguage(language) {

    const texts = translations[language];

    if (!texts) return;

    // Übersetzungen anhand der CSS-Selektoren
    Object.entries(texts).forEach(([selector, translation]) => {

        const element = document.querySelector(selector);

        if (element) {
            element.innerHTML = translation;
        }

    });

    // Elemente mit data-de, data-tr und data-ru übersetzen
    document.querySelectorAll("[data-de]").forEach((element) => {

        const translation = element.getAttribute(`data-${language}`);

        if (translation !== null) {
            element.innerHTML = translation;
        }

    });

    // Seitensprache einstellen
    document.documentElement.lang = language;

    // Seitentitel ändern
    document.title =
        language === "tr"
            ? "ROSEN & BLÄTTER München – Hediyeler ♥ Çiçekler ♥ Mutluluk"
            : language === "ru"
                ? "ROSEN & BLÄTTER München – Подарки ♥ Цветы ♥ Радость"
                : "ROSEN & BLÄTTER München – ROSEN · BLUMEN · GESCHENKE";

    // Dropdown nur ansprechen, wenn es vorhanden ist
    if (languageToggle) {
        languageToggle.value = language;
    }

    // Sprache für den nächsten Besuch speichern
    localStorage.setItem("blumenwelt-language", language);
}


// ========================================
// SPRACHAUSWAHL
// ========================================

if (languageToggle) {

    languageToggle.addEventListener("change", () => {

        setLanguage(languageToggle.value);

        // Mobiles Menü nach dem Sprachwechsel schließen
        if (mainNav) {
            mainNav.classList.remove("open");
        }

        if (menuToggle) {
            menuToggle.setAttribute("aria-expanded", "false");
            menuToggle.setAttribute("aria-label", "Menü öffnen");
        }

    });

}


// ========================================
// GESPEICHERTE SPRACHE WIEDERHERSTELLEN
// ========================================

const savedLanguage = localStorage.getItem("blumenwelt-language");

if (["de", "tr", "ru"].includes(savedLanguage)) {
    setLanguage(savedLanguage);
} else {
    setLanguage("de");
}


// ========================================
// MOBILES MENÜ
// ========================================

if (menuToggle && mainNav) {

    menuToggle.addEventListener("click", () => {

        const isOpen = mainNav.classList.toggle("open");

        menuToggle.setAttribute("aria-expanded", String(isOpen));

        menuToggle.setAttribute(
            "aria-label",
            isOpen ? "Menü schließen" : "Menü öffnen"
        );

    });

    mainNav.querySelectorAll("a").forEach((link) => {

        link.addEventListener("click", () => {

            mainNav.classList.remove("open");

            menuToggle.setAttribute("aria-expanded", "false");
            menuToggle.setAttribute("aria-label", "Menü öffnen");

        });

    });

}


// ========================================
// NACH-OBEN-BUTTON
// ========================================

if (backToTop) {

    window.addEventListener("scroll", () => {

        backToTop.classList.toggle("visible", window.scrollY > 500);

    });

    backToTop.addEventListener("click", () => {

        window.scrollTo({
            top: 0,
            behavior: "smooth"
        });

    });

}


// ========================================
// AKTUELLES JAHR
// ========================================

const yearElement = document.getElementById("year");

if (yearElement) {
    yearElement.textContent = new Date().getFullYear();
}


// ========================================
// KUNDENKONTO-NAVIGATION
// ========================================
(() => {
    const TOKEN_KEY = "bw_kunden_token";
    const API_URL = "https://casalivr.uber.space/blumenwelt-api";
    const nav = document.getElementById("mainNav");
    if (!nav) return;

    const accountLink = nav.querySelector('a[href="konto.html"]');
    if (!accountLink) return;

    const labels = {
        de: { account: "Mein Konto", accountShort: "Konto", hello: "Hallo", welcome: "Willkommen", profile: "Mein Konto", orders: "Meine Bestellungen", data: "Meine Daten", logout: "Abmelden" },
        tr: { account: "Hesabım", accountShort: "Hesap", hello: "Merhaba", welcome: "Hoş geldiniz", profile: "Hesabım", orders: "Siparişlerim", data: "Bilgilerim", logout: "Çıkış yap" },
        ru: { account: "Мой аккаунт", accountShort: "Аккаунт", hello: "Привет", welcome: "Добро пожаловать", profile: "Мой аккаунт", orders: "Мои заказы", data: "Мои данные", logout: "Выйти" }
    };
    const currentLanguage = () => localStorage.getItem("blumenwelt-language") || "de";
    const t = () => labels[currentLanguage()] || labels.de;

    const wrapper = document.createElement("div");
    wrapper.className = "nav-account";
    wrapper.id = "navAccount";
    accountLink.replaceWith(wrapper);

    // Auf dem Handy liegt der Kontobereich im Hamburger-Menü.
    const mobileCart = document.querySelector(".site-header .nav-cart-mobile");
    const menuButton = document.getElementById("menuToggle");
    let currentName = "";
    let currentFirstName = "";

    function placeAccountNavigation() {
        if (!mobileCart || !menuButton) return;
        if (window.matchMedia("(max-width: 850px)").matches) {
            wrapper.classList.add("nav-account-mobile");
            nav.append(wrapper);
        } else {
            wrapper.classList.remove("nav-account-mobile");
            nav.insertBefore(wrapper, nav.querySelector(".nav-cart, .language-toggle"));
        }
        render(currentName, currentFirstName);
    }

    placeAccountNavigation();
    window.addEventListener("resize", placeAccountNavigation);

    let menuOpen = false;
    function closeMenu() {
        menuOpen = false;
        wrapper.classList.remove("is-open");
        const button = wrapper.querySelector(".nav-account-button");
        if (button) button.setAttribute("aria-expanded", "false");
    }

    function closeMobileMenu() {
        nav.classList.remove("open");
        if (menuButton) {
            menuButton.setAttribute("aria-expanded", "false");
            menuButton.setAttribute("aria-label", "Menü öffnen");
        }
    }

    function logOut() {
        localStorage.removeItem(TOKEN_KEY);
        closeMenu();
        closeMobileMenu();
        render("");
        window.dispatchEvent(new CustomEvent("bw-kunden-auth-changed"));
        window.location.href = "konto.html";
    }

    function render(name, firstName = name) {
        const words = t();
        currentName = name || "";
        currentFirstName = firstName || "";
        wrapper.replaceChildren();
        const isMobileMenu = Boolean(menuButton && mobileCart && window.matchMedia("(max-width: 850px)").matches);

        if (isMobileMenu && name) {
            const row = document.createElement("div");
            row.className = "nav-account-mobile-greeting";
            const greeting = document.createElement("span");
            greeting.textContent = words.hello + " " + String(firstName || name).trim().split(" ")[0];
            const logoutMobile = document.createElement("button");
            logoutMobile.type = "button";
            logoutMobile.className = "nav-account-mobile-logout";
            logoutMobile.textContent = words.logout;
            logoutMobile.addEventListener("click", logOut);

            const separatorMobile = document.createElement("div");
            separatorMobile.className = "nav-account-mobile-separator";
            const accountMobile = document.createElement("a");
            accountMobile.className = "nav-account-mobile-link";
            accountMobile.href = "konto.html";
            accountMobile.innerHTML = '<span aria-hidden="true">♙</span><span>' + words.accountShort + '</span>';
            accountMobile.addEventListener("click", closeMobileMenu);
            wrapper.append(row, separatorMobile, accountMobile);
            row.append(greeting, logoutMobile);
            return;
        }

        if (isMobileMenu && !name) {
            const guest = document.createElement("a");
            guest.className = "nav-account-mobile-link";
            guest.href = "konto.html";
            guest.textContent = words.account;
            guest.addEventListener("click", closeMobileMenu);
            wrapper.append(guest);
            return;
        }

        if (!name) {
            const link = document.createElement("a");
            link.className = "nav-account-guest";
            link.href = "konto.html";
            link.innerHTML = '<span class="nav-account-icon" aria-hidden="true">♙</span><span>' + words.account + '</span>';
            wrapper.append(link);
            return;
        }

        const button = document.createElement("button");
        button.type = "button";
        button.className = "nav-account-button";
        button.setAttribute("aria-expanded", "false");
        button.setAttribute("aria-haspopup", "true");
        button.innerHTML = '<span class="nav-account-icon" aria-hidden="true">♙</span><span class="nav-account-copy"><small>' + words.welcome + '</small><strong></strong></span><span class="nav-account-chevron" aria-hidden="true">⌄</span>';
        button.querySelector("strong").textContent = name;
        button.addEventListener("click", () => {
            menuOpen = !menuOpen;
            wrapper.classList.toggle("is-open", menuOpen);
            button.setAttribute("aria-expanded", String(menuOpen));
        });

        const menu = document.createElement("div");
        menu.className = "nav-account-menu";
        const links = [
            ["konto.html", words.profile, "♙"],
            ["konto.html#meineBestellungen", words.orders, "▤"],
            ["konto.html#profilForm", words.data, "⚙"]
        ];
        links.forEach(([href, label, icon]) => {
            const a = document.createElement("a");
            a.href = href;
            a.innerHTML = '<span aria-hidden="true">' + icon + '</span><span></span>';
            a.lastElementChild.textContent = label;
            a.addEventListener("click", closeMenu);
            menu.append(a);
        });
        const separator = document.createElement("div");
        separator.className = "nav-account-separator";
        const logout = document.createElement("button");
        logout.type = "button";
        logout.className = "nav-account-logout";
        logout.innerHTML = '<span aria-hidden="true">↪</span><span></span>';
        logout.lastElementChild.textContent = words.logout;
        logout.addEventListener("click", logOut);
        menu.append(separator, logout);
        wrapper.append(button, menu);
    }

    async function refresh() {
        const token = localStorage.getItem(TOKEN_KEY);
        if (!token) {
            render("");
            return;
        }
        try {
            const response = await fetch(API_URL + "/kunden/me", {
                headers: { "Accept": "application/json", "Authorization": "Bearer " + token }
            });
            if (!response.ok) throw new Error("Kundenkonto nicht verfügbar");
            const data = await response.json();
            const customer = data.kunde || data;
            const name = customer.kundenname || customer.name || [customer.vorname, customer.nachname].filter(Boolean).join(" ");
            const firstName = customer.vorname || String(name || "").trim().split(/\\s+/)[0];
            render(name || t().account, firstName || name || t().account);
        } catch {
            render("");
        }
    }

    window.addEventListener("bw-kunden-auth-changed", refresh);
    window.addEventListener("storage", event => {
        if (event.key === TOKEN_KEY) refresh();
    });
    document.addEventListener("click", event => {
        if (!wrapper.contains(event.target)) closeMenu();
    });
    document.addEventListener("keydown", event => {
        if (event.key === "Escape") closeMenu();
    });
    refresh();
})();

// ========================================
// WARENKORB-ANZAHL SEITENÜBERGREIFEND AKTUALISIEREN
// ========================================
(() => {
    function aktualisiereGlobaleWarenkorbAnzahl() {
        let warenkorb = [];
        try {
            const token = localStorage.getItem("bw_kunden_token");
            let key = "blumenwelt_warenkorb_gast";
            if (token) {
                try {
                    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
                    key = payload && payload.sub !== undefined
                        ? "blumenwelt_warenkorb_kunde_" + String(payload.sub)
                        : "blumenwelt_warenkorb_token_" + encodeURIComponent(token);
                } catch {
                    key = "blumenwelt_warenkorb_token_" + encodeURIComponent(token);
                }
            }
            warenkorb = JSON.parse(localStorage.getItem(key) || "[]");
            if (!Array.isArray(warenkorb)) warenkorb = [];
        } catch {
            warenkorb = [];
        }

        const gesamtMenge = warenkorb.reduce((summe, artikel) => {
            return summe + Math.max(0, Number(artikel.menge) || 0);
        }, 0);

        ["warenkorbAnzahl", "warenkorbAnzahlMobile"].forEach((id) => {
            const anzeige = document.getElementById(id);
            if (anzeige) anzeige.textContent = String(gesamtMenge);
        });
    }

    aktualisiereGlobaleWarenkorbAnzahl();
    window.addEventListener("bw-kunden-auth-changed", aktualisiereGlobaleWarenkorbAnzahl);
    window.addEventListener("storage", (event) => {
        if (!event.key || event.key.startsWith("blumenwelt_warenkorb_")) aktualisiereGlobaleWarenkorbAnzahl();
    });
    window.addEventListener("pageshow", aktualisiereGlobaleWarenkorbAnzahl);
    window.addEventListener("blumenwelt-warenkorb-geaendert", aktualisiereGlobaleWarenkorbAnzahl);
})();
