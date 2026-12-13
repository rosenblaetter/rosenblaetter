document.addEventListener("DOMContentLoaded", () => {
  const API_URL = "https://casalivr.uber.space/blumenwelt-api";
  const $ = (id) => document.getElementById(id);
  const translations = {
    de: {
      requestSent: "Wenn ein Kundenkonto zu dieser E-Mail-Adresse existiert, erhalten Sie in Kürze eine E-Mail mit einem Link zum Zurücksetzen des Passworts.",
      passwordChanged: "Ihr Passwort wurde erfolgreich geändert. Sie können sich jetzt mit dem neuen Passwort anmelden.",
      passwordMismatch: "Die beiden Passwörter stimmen nicht überein.",
      genericError: "Die Anfrage konnte nicht verarbeitet werden. Bitte versuchen Sie es erneut.",
      introRequest: "Wir helfen Ihnen, wieder Zugang zu Ihrem Kundenkonto zu erhalten.",
      introReset: "Legen Sie hier ein neues Passwort für Ihr Kundenkonto fest."
    },
    tr: {
      requestSent: "Bu e-posta adresiyle bir hesap varsa, şifrenizi sıfırlamak için kısa süre içinde bir bağlantı alacaksınız.",
      passwordChanged: "Şifreniz başarıyla değiştirildi. Artık yeni şifrenizle giriş yapabilirsiniz.",
      passwordMismatch: "Girilen iki şifre birbiriyle eşleşmiyor.",
      genericError: "İstek işlenemedi. Lütfen tekrar deneyin.",
      introRequest: "Müşteri hesabınıza yeniden erişmenize yardımcı olalım.",
      introReset: "Müşteri hesabınız için burada yeni bir şifre belirleyin."
    },
    ru: {
      requestSent: "Если аккаунт с таким адресом существует, вы скоро получите письмо со ссылкой для сброса пароля.",
      passwordChanged: "Пароль успешно изменён. Теперь вы можете войти с новым паролем.",
      passwordMismatch: "Введённые пароли не совпадают.",
      genericError: "Не удалось обработать запрос. Пожалуйста, попробуйте ещё раз.",
      introRequest: "Мы поможем вам восстановить доступ к аккаунту.",
      introReset: "Установите здесь новый пароль для своего аккаунта."
    }
  };
  const language = () => {
    const selected = localStorage.getItem("blumenwelt-language") || "de";
    return translations[selected] ? selected : "de";
  };
  const t = (key) => translations[language()][key] || translations.de[key];
  const token = new URLSearchParams(window.location.search).get("token") || "";
  const requestForm = $("resetRequestForm");
  const passwordForm = $("resetPasswordForm");
  const message = $("resetMessage");

  function showMessage(text, error = false) {
    message.textContent = text;
    message.classList.toggle("is-error", error);
    message.classList.toggle("is-success", !error);
    message.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function updateMode() {
    requestForm.hidden = Boolean(token);
    passwordForm.hidden = !token;
    $("resetIntro").textContent = token ? t("introReset") : t("introRequest");
  }
  updateMode();

  async function send(path, payload) {
    const response = await fetch(API_URL + path, {
      method: "POST",
      headers: { "Accept": "application/json", "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    let data = {};
    try { data = await response.json(); } catch {}
    if (!response.ok) throw new Error(data.detail || t("genericError"));
    return data;
  }

  requestForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = requestForm.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await send("/kunden/passwort-vergessen", { email: $("resetEmail").value.trim() });
      showMessage(t("requestSent"));
      requestForm.reset();
    } catch (error) {
      showMessage(error.message || t("genericError"), true);
    } finally {
      button.disabled = false;
    }
  });

  passwordForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const password = $("newPassword").value;
    if (password !== $("confirmPassword").value) {
      showMessage(t("passwordMismatch"), true);
      return;
    }
    const button = passwordForm.querySelector('button[type="submit"]');
    button.disabled = true;
    try {
      await send("/kunden/passwort-zuruecksetzen", { token, passwort: password });
      showMessage(t("passwordChanged"));
      passwordForm.hidden = true;
      window.history.replaceState({}, document.title, window.location.pathname);
    } catch (error) {
      showMessage(error.message || t("genericError"), true);
    } finally {
      button.disabled = false;
    }
  });
});
