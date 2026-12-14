document.addEventListener("DOMContentLoaded", () => {
  const API_URL = "https://casalivr.uber.space/blumenwelt-api";
  const TOKEN_KEY = "bw_kunden_token";
  const $ = id => document.getElementById(id);
  const translations = {
    de: { welcome:"Willkommen", order:"Bestellung", noOrders:"Sie haben noch keine Bestellungen mit diesem Kundenkonto.", loggedIn:"Sie sind angemeldet.", registered:"Die Registrierung war erfolgreich. Sie können sich jetzt anmelden.", profileSaved:"Ihre Daten wurden gespeichert.", emailSent:"Wir haben einen Bestätigungslink an Ihre neue E-Mail-Adresse gesendet.", loggedOut:"Sie wurden abgemeldet.", emailConfirmed:"Ihre neue E-Mail-Adresse wurde bestätigt. Bitte melden Sie sich erneut an.", statusNew:"Neu", statusProcessing:"In Bearbeitung", statusDelivered:"Geliefert", statusCancelled:"Storniert", paymentLabel:"Zahlungsstatus", paymentPaid:"Bezahlt", paymentOpen:"Offen", paymentFailed:"Fehlgeschlagen", paymentUnknown:"Unbekannt", positions:"Positionen", quantity:"Menge", unitPrice:"Einzelpreis", imageMissing:"Kein Bild", total:"Gesamt" },
    tr: { welcome:"Hoş geldiniz", order:"Sipariş", noOrders:"Bu müşteri hesabıyla henüz siparişiniz yok.", loggedIn:"Giriş yaptınız.", registered:"Kayıt başarılı. Şimdi giriş yapabilirsiniz.", profileSaved:"Bilgileriniz kaydedildi.", emailSent:"Yeni e-posta adresinize bir onay bağlantısı gönderdik.", loggedOut:"Çıkış yaptınız.", emailConfirmed:"Yeni e-posta adresiniz onaylandı. Lütfen yeniden giriş yapın.", statusNew:"Yeni", statusProcessing:"İşleniyor", statusDelivered:"Teslim edildi", statusCancelled:"İptal edildi", paymentLabel:"Ödeme durumu", paymentPaid:"Ödendi", paymentOpen:"Beklemede", paymentFailed:"Başarısız", paymentUnknown:"Bilinmiyor", positions:"Ürünler", quantity:"Adet", unitPrice:"Birim fiyat", imageMissing:"Görsel yok", total:"Toplam" },
    ru: { welcome:"Добро пожаловать", order:"Заказ", noOrders:"У вас пока нет заказов в этом аккаунте.", loggedIn:"Вы вошли в систему.", registered:"Регистрация прошла успешно. Теперь вы можете войти.", profileSaved:"Ваши данные сохранены.", emailSent:"Мы отправили ссылку подтверждения на ваш новый адрес электронной почты.", loggedOut:"Вы вышли из системы.", emailConfirmed:"Ваш новый адрес электронной почты подтверждён. Пожалуйста, войдите снова.", statusNew:"Новый", statusProcessing:"В обработке", statusDelivered:"Доставлен", statusCancelled:"Отменён", paymentLabel:"Статус оплаты", paymentPaid:"Оплачен", paymentOpen:"Ожидает оплаты", paymentFailed:"Не удалось", paymentUnknown:"Неизвестно", positions:"Позиции", quantity:"Количество", unitPrice:"Цена за единицу", imageMissing:"Нет изображения", total:"Итого" }
  };
  const language=()=>localStorage.getItem("blumenwelt-language")||"de";
  const t=key=>(translations[language()]||translations.de)[key]||translations.de[key];
  const locale=()=>({de:"de-DE",tr:"tr-TR",ru:"ru-RU"}[language()]||"de-DE");
  let aktuellerName="", letzteBestellungen=[], sortOrder="newest";
  const auth=$("kontoAuth"), area=$("kontoBereich"), message=$("kontoMeldung");
  function meldung(text,error=false,highlight=false){
    message.textContent=text;
    message.classList.toggle("is-error",error);
    message.classList.toggle("is-success",!error);
    message.classList.remove("account-message-highlight");
    if(highlight){
      void message.offsetWidth;
      message.classList.add("account-message-highlight");
      message.scrollIntoView({behavior:"smooth",block:"center"});
    }
  }
  function token(){return localStorage.getItem(TOKEN_KEY);}
  function clearLoginFields(){
    const form=$("loginForm");
    if(form) form.reset();
    if($("loginEmail")) $("loginEmail").value="";
    if($("loginPasswort")) $("loginPasswort").value="";
  }
  async function api(path,options={}) {
    const headers={"Accept":"application/json",...(options.headers||{})};
    if(token()) headers.Authorization="Bearer "+token();
    const response=await fetch(API_URL+path,{...options,headers});
    let data={}; try{data=await response.json();}catch{}
    if(!response.ok) throw new Error(data.detail||data.nachricht||"Die Anfrage konnte nicht verarbeitet werden.");
    return data;
  }
  function showLoggedIn(value){auth.hidden=value;area.hidden=!value;}
  function showPanel(name){
    document.querySelectorAll("[data-account-tab]").forEach(button=>button.classList.toggle("is-active",button.dataset.accountTab===name));
    document.querySelectorAll("[data-account-panel]").forEach(panel=>panel.classList.toggle("is-active",panel.dataset.accountPanel===name));
  }
  document.querySelectorAll("[data-account-tab]").forEach(button=>button.addEventListener("click",()=>showPanel(button.dataset.accountTab)));
  function orderDate(order){
    const value=order.erstellt_am||order.created_at||order.datum;
    const date=value?new Date(value):null;
    return date&&!Number.isNaN(date.getTime())?date:null;
  }
  function money(value){return Number(value||0).toLocaleString(locale(),{style:"currency",currency:"EUR"});}
  function orderStatus(order){
    const raw=order.bestellstatus||order.status||"neu";
    const keys={neu:"statusNew",offen:"statusNew",in_bearbeitung:"statusProcessing",geliefert:"statusDelivered",storniert:"statusCancelled"};
    return {raw,label:keys[raw]?t(keys[raw]):raw};
  }
  function paymentStatus(order){
    const raw=String(order.zahlungsstatus||"").toLowerCase();
    if(["bezahlt","paid","completed","abgeschlossen"].includes(raw)) return {raw:"bezahlt",label:t("paymentPaid")};
    if(["offen","pending","nicht_bezahlt","unbezahlt"].includes(raw)) return {raw:"offen",label:t("paymentOpen")};
    if(["fehlgeschlagen","failed","abgebrochen","cancelled","canceled"].includes(raw)) return {raw:"fehlgeschlagen",label:t("paymentFailed")};
    return {raw:"unbekannt",label:t("paymentUnknown")};
  }
  function positionsOf(order){
    const value=order.positionen||order.bestellpositionen||order.artikel||order.items||[];
    return Array.isArray(value)?value:[];
  }
  function renderOrderCards(host,orders){
    host.replaceChildren();
    if(!orders.length){host.textContent=t("noOrders");return;}
    orders.forEach(order=>{
      const card=document.createElement("article");card.className="account-order-card";
      const head=document.createElement("div");head.className="account-order-card-head";
      const title=document.createElement("strong");title.textContent=t("order")+" "+(order.bestellnummer||order.id||"");
      const status=document.createElement("span");const s=orderStatus(order);status.className="account-status status-"+(s.raw||"neu");status.textContent=t("order")+": "+s.label;
      const payment=document.createElement("span");const p=paymentStatus(order);payment.className="account-payment-status payment-"+p.raw;payment.textContent=t("paymentLabel")+": "+p.label;
      const statusRow=document.createElement("div");statusRow.className="account-order-status-row";statusRow.append(status,payment);
      const date=document.createElement("small");const d=orderDate(order);date.textContent=d?d.toLocaleString(locale(),{dateStyle:"short",timeStyle:"short"}):"";
      head.append(title,statusRow,date);card.append(head);
      const body=document.createElement("div");body.className="account-order-card-body";
      const label=document.createElement("b");label.textContent=t("positions")+":";body.append(label);
      const positions=positionsOf(order);
      if(positions.length){
        const list=document.createElement("ul");list.className="account-order-lines";
        positions.forEach(item=>{
          const li=document.createElement("li");li.className="account-order-line";
          const name=item.produktname||item.produkt_name||item.name||item.titel||"Artikel";
          const qty=Number(item.menge||item.anzahl||item.quantity||1);
          const unit=item.einzelpreis??item.preis??item.price;
          const image=item.bild_url||item.bild||item.image_url||"";
          const imageBox=document.createElement("div");imageBox.className="account-order-product-image";
          if(image){
            const img=document.createElement("img");
            img.src=/^https?:\/\//i.test(image)?image:API_URL+(image.startsWith("/")?image:"/"+image);
            img.alt=name;img.loading="lazy";
            img.addEventListener("error",()=>{imageBox.textContent=t("imageMissing");imageBox.classList.add("is-empty");});
            imageBox.append(img);
          }else{imageBox.textContent=t("imageMissing");imageBox.classList.add("is-empty");}
          const details=document.createElement("div");details.className="account-order-product-details";
          const productName=document.createElement("strong");productName.textContent=name;
          const meta=document.createElement("span");meta.textContent=t("quantity")+": "+qty+(unit!==undefined?" · "+t("unitPrice")+": "+money(unit):"");
          details.append(productName,meta);li.append(imageBox,details);list.append(li);
        });body.append(list);
      } else {
        const note=document.createElement("p");note.className="account-order-no-lines";note.textContent="Einzelpositionen sind für diese Bestellung derzeit nicht verfügbar.";
        body.append(note);
      }
      const total=document.createElement("div");total.className="account-order-total";
      const totalLabel=document.createElement("span");totalLabel.textContent=t("total")+":";
      const totalValue=document.createElement("strong");totalValue.textContent=money(order.gesamtbetrag);
      total.append(totalLabel,totalValue);body.append(total);card.append(body);host.append(card);
    });
  }
  function renderOrders(){
    const sorted=[...letzteBestellungen].sort((a,b)=>{
      const da=orderDate(a)?.getTime()||0,db=orderDate(b)?.getTime()||0;
      return sortOrder==="newest"?db-da:da-db;
    });
    renderOrderCards($("meineBestellungen"),sorted);
    renderOrderCards($("dashboardOrders"),sorted.slice(0,3));
    $("dashboardOrderCount").textContent=String(letzteBestellungen.length);
    const latest=sorted[0], d=latest&&orderDate(latest);
    $("dashboardLastOrder").textContent=d?d.toLocaleDateString(locale()):"–";
  }
  document.querySelectorAll("[data-order-sort]").forEach(button=>button.addEventListener("click",()=>{
    sortOrder=button.dataset.orderSort;
    document.querySelectorAll("[data-order-sort]").forEach(b=>b.classList.toggle("is-active",b===button));
    renderOrders();
  }));
  async function ladeKonto(){
    const data=await api("/kunden/me"),customer=data.kunde||data;
    const fullName=customer.kundenname||customer.name||[customer.vorname,customer.nachname].filter(Boolean).join(" ");
    aktuellerName=fullName;
    $("kontoBegruessung").textContent=t("welcome")+", "+fullName;
    $("dashboardWelcome").textContent=t("welcome")+", "+fullName+"!";
    $("profilName").value=fullName;$("profilEmail").value=customer.email||"";$("profilTelefon").value=customer.telefon||"";
    $("profilStrasse").value=customer.strasse||"";$("profilPlz").value=customer.plz||"";$("profilStadt").value=customer.stadt||"";
    const result=await api("/kunden/bestellungen");
    letzteBestellungen=Array.isArray(result)?result:(result.bestellungen||[]);
    renderOrders();showPanel("dashboard");showLoggedIn(true);
  }
  $("loginForm").addEventListener("submit",async event=>{
    event.preventDefault();
    try{
      const data=await api("/kunden/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:$("loginEmail").value.trim(),passwort:$("loginPasswort").value})});
      if(!data.access_token)throw new Error("Das Backend hat kein Anmeldetoken geliefert.");
      localStorage.setItem(TOKEN_KEY,data.access_token);await ladeKonto();
      window.dispatchEvent(new CustomEvent("bw-kunden-auth-changed"));meldung(t("loggedIn"));
    }catch(error){meldung(error.message,true);}
  });
  $("registerForm").addEventListener("submit",async event=>{
    event.preventDefault();
    try{
      const parts=$("regName").value.trim().split(/\s+/);
      await api("/kunden/registrieren",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({vorname:parts.slice(0,-1).join(" "),nachname:parts.slice(-1).join(" "),email:$("regEmail").value.trim(),telefon:$("regTelefon").value.trim(),passwort:$("regPasswort").value})});
      $("registerForm").reset();meldung(t("registered"),false,true);
    }catch(error){meldung(error.message,true);}
  });
  $("profilForm").addEventListener("submit",async event=>{
    event.preventDefault();
    try{
      const parts=$("profilName").value.trim().split(/\s+/);
      await api("/kunden/me",{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({vorname:parts.slice(0,-1).join(" "),nachname:parts.slice(-1).join(" "),telefon:$("profilTelefon").value.trim()})});
      meldung(t("profileSaved"));
    }catch(error){meldung(error.message,true);}
  });
  $("adresseForm").addEventListener("submit",async event=>{
    event.preventDefault();
    try{
      await api("/kunden/me",{method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify({strasse:$("profilStrasse").value.trim(),plz:$("profilPlz").value.trim(),stadt:$("profilStadt").value.trim()})});
      meldung(t("profileSaved"));
    }catch(error){meldung(error.message,true);}
  });
  $("emailForm").addEventListener("submit",async event=>{
    event.preventDefault();
    try{
      await api("/kunden/email-aenderung/anfordern",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({neue_email:$("neueEmail").value.trim()})});
      meldung(t("emailSent"));$("emailForm").reset();
    }catch(error){meldung(error.message,true);}
  });
  $("logoutButton").addEventListener("click",()=>{
    localStorage.removeItem(TOKEN_KEY);
    clearLoginFields();
    showLoggedIn(false);
    window.dispatchEvent(new CustomEvent("bw-kunden-auth-changed"));meldung(t("loggedOut"));
  });
  const languageToggle=$("languageToggle");
  if(languageToggle)languageToggle.addEventListener("change",()=>{
    if(aktuellerName){$("kontoBegruessung").textContent=t("welcome")+", "+aktuellerName;$("dashboardWelcome").textContent=t("welcome")+", "+aktuellerName+"!";}
    if(area&&!area.hidden)renderOrders();
  });
  const emailToken=new URLSearchParams(window.location.search).get("email_token");
  if(emailToken){
    showLoggedIn(false);
    api("/kunden/email-aenderung/bestaetigen",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token:emailToken})})
      .then(()=>{localStorage.removeItem(TOKEN_KEY);window.history.replaceState({},document.title,window.location.pathname);meldung(t("emailConfirmed"));})
      .catch(error=>meldung(error.message,true));
  }else if(token()){
    ladeKonto().catch(error=>{localStorage.removeItem(TOKEN_KEY);showLoggedIn(false);meldung("Bitte melden Sie sich erneut an. "+error.message,true);});
  }else {
    clearLoginFields();
    showLoggedIn(false);
  }

  // Beim Zurückkehren zur Kontoseite ohne aktive Anmeldung keine alten Formularwerte anzeigen.
  window.addEventListener("pageshow",()=>{
    if(!token()) clearLoginFields();
  });
});