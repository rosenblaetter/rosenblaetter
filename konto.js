document.addEventListener("DOMContentLoaded", () => {
  const API_URL = "https://casalivr.uber.space/blumenwelt-api";
  const TOKEN_KEY = "bw_kunden_token";
  const $ = (id) => document.getElementById(id);
  const translations = {
    de: {
      welcome: "Willkommen", order: "Bestellung",
      noOrders: "Sie haben noch keine Bestellungen mit diesem Kundenkonto.",
      loggedIn: "Sie sind angemeldet.",
      registered: "Die Registrierung war erfolgreich. Sie können sich jetzt anmelden.",
      profileSaved: "Ihre Daten wurden gespeichert.",
      emailSent: "Wir haben einen Bestätigungslink an Ihre neue E-Mail-Adresse gesendet.",
      loggedOut: "Sie wurden abgemeldet.",
      emailConfirmed: "Ihre neue E-Mail-Adresse wurde bestätigt. Bitte melden Sie sich erneut an.",
      statusNew: "Neu", statusProcessing: "In Bearbeitung", statusDelivered: "Geliefert", statusCancelled: "Storniert"
    },
    tr: {
      welcome: "Hoş geldiniz", order: "Sipariş",
      noOrders: "Bu müşteri hesabıyla henüz siparişiniz yok.",
      loggedIn: "Giriş yaptınız.",
      registered: "Kayıt başarılı. Şimdi giriş yapabilirsiniz.",
      profileSaved: "Bilgileriniz kaydedildi.",
      emailSent: "Yeni e-posta adresinize bir onay bağlantısı gönderdik.",
      loggedOut: "Çıkış yaptınız.",
      emailConfirmed: "Yeni e-posta adresiniz onaylandı. Lütfen yeniden giriş yapın.",
      statusNew: "Yeni", statusProcessing: "İşleniyor", statusDelivered: "Teslim edildi", statusCancelled: "İptal edildi"
    },
    ru: {
      welcome: "Добро пожаловать", order: "Заказ",
      noOrders: "У вас пока нет заказов в этом аккаунте.",
      loggedIn: "Вы вошли в систему.",
      registered: "Регистрация прошла успешно. Теперь вы можете войти.",
      profileSaved: "Ваши данные сохранены.",
      emailSent: "Мы отправили ссылку подтверждения на ваш новый адрес электронной почты.",
      loggedOut: "Вы вышли из системы.",
      emailConfirmed: "Ваш новый адрес электронной почты подтверждён. Пожалуйста, войдите снова.",
      statusNew: "Новый", statusProcessing: "В обработке", statusDelivered: "Доставлен", statusCancelled: "Отменён"
    }
  };
  const language = () => localStorage.getItem("blumenwelt-language") || "de";
  const t = (key) => (translations[language()] || translations.de)[key] || translations.de[key];
  const locale = () => ({ de: "de-DE", tr: "tr-TR", ru: "ru-RU" }[language()] || "de-DE");
  let aktuellerName = "";
  let letzteBestellungen = [];
  const auth = $("kontoAuth"), area = $("kontoBereich"), message = $("kontoMeldung");

  function meldung(text, error = false) {
    message.textContent = text;
    message.classList.toggle("is-error", error);
    message.classList.toggle("is-success", !error);
  }
  function token() { return localStorage.getItem(TOKEN_KEY); }
  async function api(path, options = {}) {
    const headers = { "Accept": "application/json", ...(options.headers || {}) };
    if (token()) headers.Authorization = "Bearer " + token();
    const response = await fetch(API_URL + path, { ...options, headers });
    let data = {};
    try { data = await response.json(); } catch {}
    if (!response.ok) throw new Error(data.detail || data.nachricht || "Die Anfrage konnte nicht verarbeitet werden.");
    return data;
  }
  function showLoggedIn(value) {
    auth.hidden = value;
    area.hidden = !value;
  }
  function renderOrders(orders) {
    letzteBestellungen = Array.isArray(orders) ? orders : [];
    orders = letzteBestellungen;
    const host = $("meineBestellungen");
    if (!Array.isArray(orders) || !orders.length) {
      host.textContent = t("noOrders");
      return;
    }
    host.replaceChildren();
    orders.forEach(order => {
      const row = document.createElement("article");
      row.className = "account-order";
      const heading = document.createElement("strong");
      heading.textContent = t("order") + " " + (order.bestellnummer || "");
      const status = document.createElement("span");
      const rawStatus = order.bestellstatus || order.status || order.zahlungsstatus || "neu";
      const statusKeys = { neu: "statusNew", in_bearbeitung: "statusProcessing", geliefert: "statusDelivered", storniert: "statusCancelled" };
      status.textContent = statusKeys[rawStatus] ? t(statusKeys[rawStatus]) : rawStatus;
      const date = document.createElement("small");
      date.textContent = order.erstellt_am ? new Date(order.erstellt_am).toLocaleDateString(locale()) : "";
      const total = document.createElement("b");
      const amount = Number(order.gesamtbetrag || 0);
      total.textContent = amount.toLocaleString(locale(), { style: "currency", currency: "EUR" });
      row.append(heading, status, date, total);
      host.append(row);
    });
  }
  async function ladeKonto() {
    const data = await api("/kunden/me");
    const customer = data.kunde || data;
    const vollname = customer.kundenname || customer.name || [customer.vorname, customer.nachname].filter(Boolean).join(" ");
    aktuellerName = vollname;
    $("kontoBegruessung").textContent = t("welcome") + ", " + vollname;
    $("profilName").value = vollname;
    $("profilEmail").value = customer.email || "";
    $("profilTelefon").value = customer.telefon || "";
    $("profilStrasse").value = customer.strasse || "";
    $("profilPlz").value = customer.plz || "";
    $("profilStadt").value = customer.stadt || "";
    const orders = await api("/kunden/bestellungen");
    renderOrders(orders.bestellungen || orders);
    showLoggedIn(true);
  }

  $("loginForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      const data = await api("/kunden/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: $("loginEmail").value.trim(), passwort: $("loginPasswort").value }) });
      if (!data.access_token) throw new Error("Das Backend hat kein Anmeldetoken geliefert.");
      localStorage.setItem(TOKEN_KEY, data.access_token);
      await ladeKonto();
      window.dispatchEvent(new CustomEvent("bw-kunden-auth-changed"));
      meldung(t("loggedIn"));
    } catch (error) { meldung(error.message, true); }
  });

  $("registerForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api("/kunden/registrieren", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
        vorname: $("regName").value.trim().split(/\s+/).slice(0, -1).join(" "),
        nachname: $("regName").value.trim().split(/\s+/).slice(-1).join(" "), email: $("regEmail").value.trim(),
        telefon: $("regTelefon").value.trim(), passwort: $("regPasswort").value
      }) });
      meldung(t("registered"));
      $("registerForm").reset();
    } catch (error) { meldung(error.message, true); }
  });

  $("profilForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api("/kunden/me", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
        vorname: $("profilName").value.trim().split(/\s+/).slice(0, -1).join(" "),
        nachname: $("profilName").value.trim().split(/\s+/).slice(-1).join(" "), telefon: $("profilTelefon").value.trim(),
        strasse: $("profilStrasse").value.trim(), plz: $("profilPlz").value.trim(), stadt: $("profilStadt").value.trim()
      }) });
      meldung(t("profileSaved"));
    } catch (error) { meldung(error.message, true); }
  });

  $("emailForm").addEventListener("submit", async event => {
    event.preventDefault();
    try {
      await api("/kunden/email-aenderung/anfordern", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ neue_email: $("neueEmail").value.trim() }) });
      meldung(t("emailSent"));
      $("emailForm").reset();
    } catch (error) { meldung(error.message, true); }
  });

  $("logoutButton").addEventListener("click", () => {
    localStorage.removeItem(TOKEN_KEY);
    showLoggedIn(false);
    window.dispatchEvent(new CustomEvent("bw-kunden-auth-changed"));
    meldung(t("loggedOut"));
  });

  const languageToggle = $("languageToggle");
  if (languageToggle) {
    languageToggle.addEventListener("change", () => {
      if (aktuellerName) $("kontoBegruessung").textContent = t("welcome") + ", " + aktuellerName;
      if (area && !area.hidden) renderOrders(letzteBestellungen);
    });
  }

  const emailToken = new URLSearchParams(window.location.search).get("email_token");
  if (emailToken) {
    showLoggedIn(false);
    api("/kunden/email-aenderung/bestaetigen", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: emailToken })
    }).then(() => {
      localStorage.removeItem(TOKEN_KEY);
      window.history.replaceState({}, document.title, window.location.pathname);
      meldung(t("emailConfirmed"));
    }).catch(error => meldung(error.message, true));
  } else if (token()) {
    ladeKonto().catch(error => {
      localStorage.removeItem(TOKEN_KEY);
      showLoggedIn(false);
      meldung("Bitte melden Sie sich erneut an. " + error.message, true);
    });
  } else showLoggedIn(false);
});