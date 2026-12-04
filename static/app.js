/* SDU Hub — single-page front-end (no framework). Views: home, chat, search, faq, history, admin. */
"use strict";

/* ---------------- i18n ---------------- */
const I18N = {
  ru: {
    nav_home: "Главная", nav_ask: "Спросить", nav_search: "Поиск", nav_faq: "FAQ", nav_history: "История", nav_admin: "Админ",
    hero_hi: "Сәлем! 👋", hero_title: "Есть вопрос по учёбе в SDU?",
    ask_placeholder: "Например: как пересдать FX?", message_placeholder: "Сообщение…",
    services: "Темы", popular: "Часто спрашивают", all: "Все",
    install_title: "Установите SDU Hub", install_text: "Иконка на экране телефона, открывается как приложение.", install_btn: "Установить",
    chat_empty_title: "Чем помочь?", chat_empty_text: "Отвечаю только по официальным документам SDU и показываю источник.",
    online: "● отвечает по {n} документам", new_chat: "Новый чат",
    search_sub: "Смысловой поиск по регламентам, правилам и инструкциям.", search_placeholder: "Стипендия, справка, календарь…",
    all_cats: "Все", no_results: "Ничего не нашлось. Попробуйте другие слова.", search_hint: "Введите запрос, чтобы найти нужный раздел.",
    faq_sub: "Популярные вопросы по темам. Нажмите — бот ответит со ссылкой на документ.", questions: "вопроса",
    history_sub: "Ваши прошлые диалоги хранятся только на этом устройстве.", clear: "Очистить", history_empty: "Пока пусто. Задайте первый вопрос!",
    admin_title: "Панель администратора", admin_sub: "Аналитика вопросов и управление документами.", admin_token: "Токен администратора",
    sign_in: "Войти", admin_error: "Неверный токен.", top_questions: "Популярные вопросы", unanswered: "Вопросы без ответа",
    add_doc: "Добавить документ", doc_title: "Название", doc_category: "Категория", doc_url: "Ссылка на источник", doc_body: "Текст (разделы через ## Заголовок)",
    publish: "Опубликовать", documents: "Документы в базе",
    m_total: "Всего вопросов", m_answered: "С ответом", m_helpful: "Полезных ответов", m_latency: "Среднее время",
    open_source: "Открыть источник", full_doc: "Весь документ", helpful: "Полезно", not_helpful: "Не полезно", copy: "Копировать", copied: "Скопировано",
    comment_ph: "Что не так? (необязательно)", send: "Отправить", thanks: "Спасибо за отзыв!",
    verdict_yes: "ДА", verdict_no: "НЕТ", searching: "Ищу в документах…", error_net: "Сервер недоступен. Попробуйте ещё раз.", rate_limited: "Слишком много вопросов подряд. Подождите минуту.",
    followup_contact: "Куда обратиться?", followup_more: "Расскажи подробнее", mic_unsupported: "Голосовой ввод не поддерживается в этом браузере",
    doc_added: "Документ добавлен, индекс обновлён", footer_note: "Ответы строятся только из официальных документов SDU.",
    mode_llm: "AI-ответ", mode_extractive: "из документов", stat_docs: "{n} документов", stat_langs: "RU · KZ · EN", stat_ai: "AI-ответы",
    section: "Раздел",
    nav_account: "Аккаунт", login_title: "Вход для студентов SDU", login_sub: "Войдите корпоративной почтой @sdu.edu.kz. Без входа сайтом тоже можно пользоваться.",
    perk_history: "История вопросов сохраняется на всех ваших устройствах", perk_private: "Пароль не передаётся нам: вход идёт через Google", perk_free: "Бесплатно и без лишних данных: только имя и почта",
    login_off: "Вход пока не настроен администратором.", my_history: "Мои вопросы", admin_by_token: "Вход для администратора по токену", logout: "Выйти", sign_in_short: "Войти",
    role_student: "Студент SDU", role_admin: "Администратор", logged_out: "Вы вышли из аккаунта", welcome: "Вы вошли как {name}",
    hero_hi_name: "Сәлем, {name}! 👋", login_failed: "Не удалось войти. Попробуйте ещё раз.", login_domain: "Войдите почтой @sdu.edu.kz",
    history_sub_in: "Ваши диалоги сохранены в аккаунте {email}.",
  },
  kk: {
    nav_home: "Басты", nav_ask: "Сұрау", nav_search: "Іздеу", nav_faq: "FAQ", nav_history: "Тарих", nav_admin: "Әкімші",
    hero_hi: "Сәлем! 👋", hero_title: "SDU-дағы оқу бойынша сұрағың бар ма?",
    ask_placeholder: "Мысалы: FX қалай қайта тапсырамын?", message_placeholder: "Хабарлама…",
    services: "Тақырыптар", popular: "Жиі қойылатын сұрақтар", all: "Барлығы",
    install_title: "SDU Hub орнатыңыз", install_text: "Телефон экранында белгіше, қосымша сияқты ашылады.", install_btn: "Орнату",
    chat_empty_title: "Қалай көмектесейін?", chat_empty_text: "Тек SDU ресми құжаттары бойынша жауап беремін және дереккөзді көрсетемін.",
    online: "● {n} құжат бойынша жауап береді", new_chat: "Жаңа чат",
    search_sub: "Ережелер мен нұсқаулықтар бойынша мағыналық іздеу.", search_placeholder: "Шәкіртақы, анықтама, күнтізбе…",
    all_cats: "Барлығы", no_results: "Ештеңе табылмады. Басқа сөздермен көріңіз.", search_hint: "Қажетті бөлімді табу үшін сұрау енгізіңіз.",
    faq_sub: "Тақырыптар бойынша танымал сұрақтар. Басыңыз — бот құжатқа сілтемемен жауап береді.", questions: "сұрақ",
    history_sub: "Бұрынғы диалогтарыңыз тек осы құрылғыда сақталады.", clear: "Тазалау", history_empty: "Әзірге бос. Алғашқы сұрағыңызды қойыңыз!",
    admin_title: "Әкімші панелі", admin_sub: "Сұрақтар аналитикасы және құжаттарды басқару.", admin_token: "Әкімші токені",
    sign_in: "Кіру", admin_error: "Токен қате.", top_questions: "Танымал сұрақтар", unanswered: "Жауапсыз сұрақтар",
    add_doc: "Құжат қосу", doc_title: "Атауы", doc_category: "Санаты", doc_url: "Дереккөз сілтемесі", doc_body: "Мәтін (бөлімдер ## Тақырып арқылы)",
    publish: "Жариялау", documents: "Базадағы құжаттар",
    m_total: "Барлық сұрақ", m_answered: "Жауап берілді", m_helpful: "Пайдалы жауаптар", m_latency: "Орташа уақыт",
    open_source: "Дереккөзді ашу", full_doc: "Толық құжат", helpful: "Пайдалы", not_helpful: "Пайдасыз", copy: "Көшіру", copied: "Көшірілді",
    comment_ph: "Не дұрыс емес? (міндетті емес)", send: "Жіберу", thanks: "Пікіріңізге рахмет!",
    verdict_yes: "ИӘ", verdict_no: "ЖОҚ", searching: "Құжаттардан іздеп жатырмын…", error_net: "Сервер қолжетімсіз. Қайталап көріңіз.", rate_limited: "Сұрақтар тым көп. Бір минут күтіңіз.",
    followup_contact: "Қайда хабарласу керек?", followup_more: "Толығырақ айтшы", mic_unsupported: "Бұл браузерде дауыспен енгізу жоқ",
    doc_added: "Құжат қосылды, индекс жаңартылды", footer_note: "Жауаптар тек SDU ресми құжаттарынан құрылады.",
    mode_llm: "AI-жауап", mode_extractive: "құжаттардан", stat_docs: "{n} құжат", stat_langs: "RU · KZ · EN", stat_ai: "AI-жауаптар",
    section: "Бөлім",
    nav_account: "Аккаунт", login_title: "SDU студенттеріне кіру", login_sub: "@sdu.edu.kz корпоративтік поштаңызбен кіріңіз. Кірмей-ақ та сайтты қолдануға болады.",
    perk_history: "Сұрақтар тарихы барлық құрылғыларыңызда сақталады", perk_private: "Құпиясөз бізге берілмейді: кіру Google арқылы", perk_free: "Тегін, тек атыңыз бен поштаңыз",
    login_off: "Кіруді әкімші әлі баптаған жоқ.", my_history: "Менің сұрақтарым", admin_by_token: "Әкімшіге токенмен кіру", logout: "Шығу", sign_in_short: "Кіру",
    role_student: "SDU студенті", role_admin: "Әкімші", logged_out: "Аккаунттан шықтыңыз", welcome: "Сіз {name} ретінде кірдіңіз",
    hero_hi_name: "Сәлем, {name}! 👋", login_failed: "Кіру сәтсіз аяқталды. Қайталап көріңіз.", login_domain: "@sdu.edu.kz поштасымен кіріңіз",
    history_sub_in: "Диалогтарыңыз {email} аккаунтында сақталған.",
  },
  en: {
    nav_home: "Home", nav_ask: "Ask", nav_search: "Search", nav_faq: "FAQ", nav_history: "History", nav_admin: "Admin",
    hero_hi: "Hello! 👋", hero_title: "Got a question about studying at SDU?",
    ask_placeholder: "For example: how do I retake an FX?", message_placeholder: "Message…",
    services: "Topics", popular: "Frequently asked", all: "All",
    install_title: "Install SDU Hub", install_text: "An icon on your home screen that opens like an app.", install_btn: "Install",
    chat_empty_title: "How can I help?", chat_empty_text: "I answer only from official SDU documents and show the source.",
    online: "● answering from {n} documents", new_chat: "New chat",
    search_sub: "Semantic search across regulations, rules and instructions.", search_placeholder: "Scholarship, certificate, calendar…",
    all_cats: "All", no_results: "Nothing found. Try other words.", search_hint: "Type a query to find the right section.",
    faq_sub: "Popular questions by topic. Tap one and the bot answers with a link to the document.", questions: "questions",
    history_sub: "Your past conversations are stored only on this device.", clear: "Clear", history_empty: "Nothing yet. Ask your first question!",
    admin_title: "Admin panel", admin_sub: "Question analytics and document management.", admin_token: "Admin token",
    sign_in: "Sign in", admin_error: "Wrong token.", top_questions: "Top questions", unanswered: "Unanswered questions",
    add_doc: "Add a document", doc_title: "Title", doc_category: "Category", doc_url: "Source link", doc_body: "Text (sections as ## Heading)",
    publish: "Publish", documents: "Documents in the base",
    m_total: "Total questions", m_answered: "Answered", m_helpful: "Helpful answers", m_latency: "Average time",
    open_source: "Open source", full_doc: "Full document", helpful: "Helpful", not_helpful: "Not helpful", copy: "Copy", copied: "Copied",
    comment_ph: "What was wrong? (optional)", send: "Send", thanks: "Thanks for the feedback!",
    verdict_yes: "YES", verdict_no: "NO", searching: "Searching the documents…", error_net: "Server unavailable. Try again.", rate_limited: "Too many questions in a row. Please wait a minute.",
    followup_contact: "Whom should I contact?", followup_more: "Tell me more", mic_unsupported: "Voice input is not supported in this browser",
    doc_added: "Document added, index rebuilt", footer_note: "Answers are built only from official SDU documents.",
    mode_llm: "AI answer", mode_extractive: "from documents", stat_docs: "{n} documents", stat_langs: "RU · KZ · EN", stat_ai: "AI answers",
    section: "Section",
    nav_account: "Account", login_title: "Sign in for SDU students", login_sub: "Use your @sdu.edu.kz university account. You can also use the site without signing in.",
    perk_history: "Your question history is kept on all your devices", perk_private: "We never see your password: sign-in goes through Google", perk_free: "Free, and we only keep your name and email",
    login_off: "Sign-in has not been set up by the administrator yet.", my_history: "My questions", admin_by_token: "Administrator sign-in with a token", logout: "Sign out", sign_in_short: "Sign in",
    role_student: "SDU student", role_admin: "Administrator", logged_out: "You have signed out", welcome: "Signed in as {name}",
    hero_hi_name: "Hello, {name}! 👋", login_failed: "Sign-in failed. Please try again.", login_domain: "Please use your @sdu.edu.kz account",
    history_sub_in: "Your conversations are saved in the account {email}.",
  },
};
const LANG_LABELS = { ru: "RU", kk: "KZ", en: "EN" };
const SPEECH_LANG = { ru: "ru-RU", kk: "kk-KZ", en: "en-US" };
const state = {
  lang: localStorage.getItem("hub.lang") || "ru",
  view: "home",
  faq: [], categories: [], health: null,
  chat: { id: null, turns: [] },      // current conversation: [{q, a, mode, citations, query_id}]
  busy: false,
  adminToken: sessionStorage.getItem("hub.admin") || "",
  user: null,          // signed-in SDU account from /api/me
  serverHistory: [],   // conversations of the signed-in user
  searchCat: "",
};
const t = (key, vars = {}) => (I18N[state.lang][key] || I18N.en[key] || key).replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const icon = (name) => `<svg><use href="#i-${name}"/></svg>`;

async function api(path, options = {}) {
  const res = await fetch(path, { ...options, headers: { "Content-Type": "application/json", ...(options.headers || {}) } });
  if (!res.ok) { const err = new Error(res.status); err.status = res.status; throw err; }
  return res.json();
}
function toast(msg) {
  const el = $("#toast"); el.textContent = msg; el.classList.add("show");
  clearTimeout(toast._t); toast._t = setTimeout(() => el.classList.remove("show"), 2200);
}

/* ---------------- language ---------------- */
function applyLang() {
  document.documentElement.lang = state.lang === "kk" ? "kk" : state.lang;
  $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  $$("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  $$("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); });
  $$(".lang-switch").forEach((box) => {
    box.innerHTML = Object.entries(LANG_LABELS).map(([code, label]) =>
      `<button type="button" data-lang="${code}" class="${code === state.lang ? "on" : ""}">${label}</button>`).join("");
  });
  renderStats(); renderServices(); renderPopular(); renderFaq(); renderSuggestions(); renderSearchCats(); renderHistory(); renderAccount();
  if (state.health) $("#bot-status").textContent = t("online", { n: state.health.documents });
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-lang]");
  if (b) { state.lang = b.dataset.lang; localStorage.setItem("hub.lang", state.lang); applyLang(); }
});

/* ---------------- routing ---------------- */
function show(view, { push = true } = {}) {
  if (!document.getElementById(`view-${view}`)) view = "home";
  state.view = view;
  $$(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${view}`));
  $$("[data-view]").forEach((b) => b.classList.toggle("active", b.dataset.view === view && (b.classList.contains("tab") || b.classList.contains("nav-btn"))));
  $("#app").classList.toggle("in-chat", view === "chat");
  if (push && location.hash !== `#${view}`) history.pushState({ view }, "", `#${view}`);
  if (view === "chat") setTimeout(() => $("#chat-input").focus({ preventScroll: true }), 250);
  if (view === "history") renderHistory();
  if (view === "admin" && (state.adminToken || state.user?.is_admin)) loadAdmin();
  if (view === "account") renderGoogleButton();
  if (view !== "chat") window.scrollTo({ top: 0 });
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-view]");
  if (b && !b.closest(".lang-switch")) { e.preventDefault(); show(b.dataset.view); }
});
window.addEventListener("popstate", () => show(location.hash.slice(1) || "home", { push: false }));

/* ---------------- home ---------------- */
function faqTitle(cat) { return cat.title[state.lang] || cat.title.en; }
function faqQuestion(q) { return q[state.lang] || q.en; }
function renderStats() {
  const h = state.health; if (!h) return;
  $("#hero-stats").innerHTML =
    `<span class="stat-pill"><i></i>${esc(t("stat_docs", { n: h.documents }))}</span>` +
    `<span class="stat-pill">${t("stat_langs")}</span>` + (h.llm ? `<span class="stat-pill">✦ ${t("stat_ai")}</span>` : "");
}
function renderServices() {
  $("#services").innerHTML = state.faq.map((cat, i) =>
    `<button class="service" data-faq-cat="${cat.id}"><span class="ico tone-${i % 5}">${icon(cat.icon)}</span>${esc(faqTitle(cat))}</button>`).join("");
}
function renderPopular() {
  const qs = state.faq.slice(0, 4).map((cat) => ({ q: faqQuestion(cat.questions[0]), cat }));
  $("#popular").innerHTML = qs.map(({ q, cat }) =>
    `<button class="list-item" data-ask="${esc(q)}"><span class="li-ico">${icon(cat.icon)}</span><span class="li-text">${esc(q)}<small>${esc(faqTitle(cat))}</small></span>${icon("chev")}</button>`).join("");
}
document.addEventListener("click", (e) => {
  const s = e.target.closest("[data-faq-cat]");
  if (s) { show("faq"); setTimeout(() => openFaqCat(s.dataset.faqCat), 80); }
  const a = e.target.closest("[data-ask]");
  if (a) { e.preventDefault(); askFromAnywhere(a.dataset.ask); }
});
$("#home-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = $("#home-input").value.trim(); if (q.length < 2) return;
  $("#home-input").value = ""; askFromAnywhere(q);
});
function askFromAnywhere(q) { show("chat"); setTimeout(() => ask(q), 120); }

/* PWA install prompt */
let deferredInstall = null;
window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); deferredInstall = e; $("#install-card").classList.remove("hidden"); });
$("#install-btn").addEventListener("click", async () => {
  if (!deferredInstall) return;
  deferredInstall.prompt(); await deferredInstall.userChoice; deferredInstall = null; $("#install-card").classList.add("hidden");
});

/* ---------------- chat ---------------- */
function renderSuggestions() {
  const qs = state.faq.map((c) => faqQuestion(c.questions[0])).slice(0, 4);
  $("#chat-suggestions").innerHTML = qs.map((q) => `<button class="chip" data-ask="${esc(q)}">${esc(q)}</button>`).join("");
}
function scrollChat() { const box = $("#chat-scroll"); requestAnimationFrame(() => box.scrollTo({ top: box.scrollHeight, behavior: "smooth" })); }

const VERDICT_RE = { yes: /^\s*(yes|да|иә|иа)\b[.,!:]?\s*/i, no: /^\s*(no|нет|жоқ|жок)\b[.,!:]?\s*/i };
function formatAnswer(text, citations) {
  let verdict = "";
  let body = text;
  if (VERDICT_RE.yes.test(body)) { verdict = "yes"; body = body.replace(VERDICT_RE.yes, ""); }
  else if (VERDICT_RE.no.test(body)) { verdict = "no"; body = body.replace(VERDICT_RE.no, ""); }
  const known = new Set(citations.map((c) => c.n));
  let wordIndex = 0;
  const html = esc(body).split(/(\[\d+\])/).map((part) => {
    const m = part.match(/^\[(\d+)\]$/);
    if (m) return known.has(+m[1]) ? `<span class="cite" data-cite="${m[1]}">${m[1]}</span>` : "";
    return part.split(/(\s+)/).map((w) => (w.trim() ? `<span class="word" style="animation-delay:${Math.min(wordIndex++ * 18, 1400)}ms">${w}</span>` : w)).join("");
  }).join("").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  const pill = verdict ? `<span class="verdict ${verdict}">${t(verdict === "yes" ? "verdict_yes" : "verdict_no")}</span><br>` : "";
  return { html: pill + html, words: wordIndex };
}

function addUserMsg(q) {
  $("#chat-empty").classList.add("hidden");
  const el = document.createElement("div"); el.className = "msg user"; el.textContent = q;
  $("#messages").appendChild(el); scrollChat();
}
function addTyping() {
  const el = document.createElement("div"); el.className = "typing";
  el.innerHTML = `<span class="dots"><b></b><b></b><b></b></span><span>${t("searching")}</span>`;
  $("#messages").appendChild(el); scrollChat(); return el;
}
function addBotMsg(r, { animate = true } = {}) {
  const wrap = document.createElement("div"); wrap.className = "msg bot";
  const { html, words } = formatAnswer(r.answer, r.citations || []);
  const delay = animate ? Math.min(words * 18, 1400) : 0;
  const sources = (r.citations || []).map((c, i) =>
    `<button class="source" data-src="${c.n}" style="animation-delay:${delay + 120 + i * 90}ms"><span class="num">${c.n}</span>
      <span class="s-text">${esc(c.document)}<small>${esc(c.section)} · ${esc(c.category)}</small></span>${icon("chev")}</button>`).join("");
  const followups = r.answered ? [t("followup_more"), t("followup_contact")] : [];
  wrap.innerHTML = `<div class="bubble ${r.answered ? "" : "fallback"}">${html}</div>
    ${sources ? `<div class="sources">${sources}</div>` : ""}
    <div class="msg-actions" style="animation-delay:${delay + 300}ms">
      ${r.query_id ? `<button data-fb="1" aria-label="${t("helpful")}">${icon("up")}</button><button data-fb="0" aria-label="${t("not_helpful")}">${icon("down")}</button>` : ""}
      <button data-copy>${icon("copy")}<span>${t("copy")}</span></button>
      <span class="meta">${r.mode === "llm" ? "✦ " + t("mode_llm") : t("mode_extractive")}${r.latency_ms != null ? ` · ${(r.latency_ms / 1000).toFixed(1)}s` : ""}</span>
    </div>
    ${followups.length ? `<div class="followups">${followups.map((f) => `<button class="chip" data-follow="${esc(f)}">${esc(f)}</button>`).join("")}</div>` : ""}`;
  wrap._data = r;
  if (!animate) $$(".word, .source, .msg-actions", wrap).forEach((el) => { el.style.animation = "none"; el.style.opacity = 1; });
  $("#messages").appendChild(wrap); scrollChat();
}

async function ask(q) {
  q = (q || "").trim();
  if (q.length < 2 || state.busy) return;
  state.busy = true; $("#chat-send").disabled = true;
  if (!state.chat.id) state.chat = { id: Date.now().toString(36), turns: [] };
  addUserMsg(q);
  const typing = addTyping();
  const history = state.chat.turns.slice(-3).map((x) => ({ q: x.q, a: x.a.slice(0, 1500) }));
  try {
    const [r] = await Promise.all([
      api("/api/ask", { method: "POST", body: JSON.stringify({ query: q, history }) }),
      new Promise((res) => setTimeout(res, 650)), // keep the typing indicator visible for a moment
    ]);
    typing.remove();
    addBotMsg(r);
    state.chat.turns.push({ q, a: r.answer, mode: r.mode, citations: r.citations, answered: r.answered, query_id: r.query_id, latency_ms: r.latency_ms });
    saveConversation();
  } catch (err) {
    typing.remove();
    addBotMsg({ answer: t(err.status === 429 ? "rate_limited" : "error_net"), citations: [], answered: false });
  } finally {
    state.busy = false; $("#chat-send").disabled = false;
  }
}
$("#chat-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = $("#chat-input").value; $("#chat-input").value = ""; ask(q);
});
$("#new-chat").addEventListener("click", () => resetChat());
function resetChat() {
  state.chat = { id: null, turns: [] };
  $("#messages").innerHTML = ""; $("#chat-empty").classList.remove("hidden");
}

/* message actions: citations, feedback, copy, follow-ups */
$("#messages").addEventListener("click", async (e) => {
  const msg = e.target.closest(".msg.bot"); if (!msg) return;
  const r = msg._data;
  const src = e.target.closest("[data-src], [data-cite]");
  if (src) { const n = +(src.dataset.src || src.dataset.cite); openSheet(r.citations.find((c) => c.n === n)); return; }
  const fb = e.target.closest("[data-fb]");
  if (fb && r.query_id) {
    const helpful = fb.dataset.fb === "1";
    $$("[data-fb]", msg).forEach((b) => b.classList.toggle("on", b === fb));
    if (helpful) { await sendFeedback(r.query_id, true, ""); return; }
    if (!$(".feedback-box", msg)) {
      const box = document.createElement("form"); box.className = "feedback-box";
      box.innerHTML = `<input maxlength="500" placeholder="${esc(t("comment_ph"))}"><button class="btn primary small" type="submit">${t("send")}</button>`;
      box.addEventListener("submit", async (ev) => { ev.preventDefault(); await sendFeedback(r.query_id, false, $("input", box).value); box.remove(); });
      $(".msg-actions", msg).after(box); $("input", box).focus();
    }
    return;
  }
  if (e.target.closest("[data-copy]")) {
    const text = r.answer + (r.citations?.length ? "\n\n" + r.citations.map((c) => `[${c.n}] ${c.document} — ${c.url}`).join("\n") : "");
    try { await navigator.clipboard.writeText(text); toast(t("copied")); } catch { /* clipboard blocked */ }
    return;
  }
  const follow = e.target.closest("[data-follow]");
  if (follow) ask(follow.dataset.follow);
});
async function sendFeedback(id, helpful, comment) {
  try { await api("/api/feedback", { method: "POST", body: JSON.stringify({ query_id: id, helpful, comment }) }); toast(t("thanks")); } catch { toast(t("error_net")); }
}

/* source bottom sheet */
function openSheet(c) {
  if (!c) return;
  $("#sheet-cat").textContent = c.category;
  $("#sheet-title").textContent = c.document;
  $("#sheet-section").textContent = `${t("section")}: ${c.section}`;
  $("#sheet-body").textContent = c.snippet;
  $("#sheet-link").href = c.url;
  $("#sheet-body").classList.remove("full");
  $("#sheet-full").dataset.slug = c.slug || ""; $("#sheet-full").classList.toggle("hidden", !c.slug);
  $("#sheet").classList.add("open"); $("#sheet-backdrop").classList.add("open");
}
$("#sheet-full").addEventListener("click", async () => {
  const slug = $("#sheet-full").dataset.slug; if (!slug) return;
  try {
    const d = await api(`/api/documents/${encodeURIComponent(slug)}`);
    $("#sheet-section").textContent = d.source_note || "";
    $("#sheet-body").classList.add("full"); $("#sheet-body").innerHTML = esc(d.body).replace(/^#+\s*(.+)$/gm, "<b class=\"doc-h\">$1</b>").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>"); $("#sheet-body").scrollTop = 0;
    $("#sheet-full").classList.add("hidden");
  } catch { toast(t("error_net")); }
});
function closeSheet() { $("#sheet").classList.remove("open"); $("#sheet-backdrop").classList.remove("open"); }
$("#sheet-close").addEventListener("click", closeSheet);
$("#sheet-backdrop").addEventListener("click", closeSheet);
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSheet(); });
let sheetStartY = null;
$("#sheet").addEventListener("touchstart", (e) => { sheetStartY = e.touches[0].clientY; }, { passive: true });
$("#sheet").addEventListener("touchend", (e) => { if (sheetStartY !== null && e.changedTouches[0].clientY - sheetStartY > 80) closeSheet(); sheetStartY = null; });

/* voice input (Web Speech API) */
$$("[data-mic]").forEach((btn) => btn.addEventListener("click", () => {
  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Rec) { toast(t("mic_unsupported")); return; }
  const input = document.getElementById(btn.dataset.mic);
  const rec = new Rec(); rec.lang = SPEECH_LANG[state.lang]; rec.interimResults = true;
  btn.classList.add("listening");
  rec.onresult = (ev) => { input.value = [...ev.results].map((x) => x[0].transcript).join(" "); };
  rec.onend = () => { btn.classList.remove("listening"); if (input.value.trim().length > 2) input.form.requestSubmit(); };
  rec.onerror = () => btn.classList.remove("listening");
  rec.start();
}));

/* ---------------- history (localStorage) ---------------- */
const HKEY = "hub.history";
const loadLocalHistory = () => { try { return JSON.parse(localStorage.getItem(HKEY)) || []; } catch { return []; } };
// signed in: conversations live in the account (server); anonymous: only in this browser
const loadHistory = () => (state.user ? state.serverHistory : loadLocalHistory());
function saveConversation() {
  const conv = { id: state.chat.id, ts: Date.now(), turns: state.chat.turns };
  if (state.user) {
    state.serverHistory = [conv, ...state.serverHistory.filter((c) => c.id !== conv.id)];
    putConversation(conv).catch(() => {});
    return;
  }
  const all = loadLocalHistory().filter((c) => c.id !== conv.id);
  all.unshift(conv);
  localStorage.setItem(HKEY, JSON.stringify(all.slice(0, 30)));
}
function putConversation(conv) {
  const turns = conv.turns.map((x) => ({ q: x.q, a: x.a, mode: x.mode, citations: x.citations, answered: x.answered, query_id: x.query_id, latency_ms: x.latency_ms }));
  return api(`/api/conversations/${encodeURIComponent(conv.id)}`, { method: "PUT", body: JSON.stringify({ title: (turns[0]?.q || "…").slice(0, 200), turns: turns.slice(-60) }) });
}
async function loadServerHistory() {
  const rows = await api("/api/conversations");
  state.serverHistory = rows.map((r) => ({ id: r.id, ts: Date.parse(r.updated_at.replace(" ", "T") + "Z"), turns: r.turns }));
}
function renderHistory() {
  const all = loadHistory();
  const sub = $("#view-history .page-head p");
  if (sub) sub.textContent = state.user ? t("history_sub_in", { email: state.user.email }) : t("history_sub");
  const box = $("#history-list");
  if (!all.length) { box.innerHTML = `<div class="empty-state">${icon("clock")}<p>${t("history_empty")}</p></div>`; return; }
  const fmt = new Intl.DateTimeFormat(state.lang === "kk" ? "kk-KZ" : state.lang, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  box.innerHTML = all.map((c) =>
    `<button class="list-item" data-conv="${c.id}"><span class="li-ico">${icon("spark")}</span>
      <span class="li-text">${esc(c.turns[0]?.q)}<small>${fmt.format(c.ts)} · ${c.turns.length} ✦</small></span>${icon("chev")}</button>`).join("");
}
$("#history-list").addEventListener("click", (e) => {
  const b = e.target.closest("[data-conv]"); if (!b) return;
  const conv = loadHistory().find((c) => c.id === b.dataset.conv); if (!conv) return;
  resetChat(); state.chat = { id: conv.id, turns: conv.turns };
  show("chat");
  conv.turns.forEach((turn) => { addUserMsg(turn.q); addBotMsg({ answer: turn.a, citations: turn.citations || [], answered: turn.answered !== false, query_id: turn.query_id, mode: turn.mode, latency_ms: turn.latency_ms }, { animate: false }); });
});
$("#clear-history").addEventListener("click", async () => {
  if (state.user) { try { await api("/api/conversations", { method: "DELETE" }); state.serverHistory = []; } catch { toast(t("error_net")); } }
  else localStorage.removeItem(HKEY);
  renderHistory();
});

/* ---------------- search ---------------- */
function renderSearchCats() {
  const cats = [{ name: "", label: t("all_cats") }, ...state.categories.map((c) => ({ name: c.name, label: c.name }))];
  $("#search-cats").innerHTML = cats.map((c) => `<button class="chip ${c.name === state.searchCat ? "on" : ""}" data-cat="${esc(c.name)}">${esc(c.label)}</button>`).join("");
  if (!$("#search-results").children.length) $("#search-results").innerHTML = `<div class="empty-state">${icon("search")}<p>${t("search_hint")}</p></div>`;
}
$("#search-cats").addEventListener("click", (e) => {
  const b = e.target.closest("[data-cat]"); if (!b) return;
  state.searchCat = b.dataset.cat; renderSearchCats(); runSearch();
});
let searchTimer;
$("#search-input").addEventListener("input", () => { clearTimeout(searchTimer); searchTimer = setTimeout(runSearch, 280); });
$("#search-form").addEventListener("submit", (e) => { e.preventDefault(); runSearch(); });
function highlight(text, q) {
  const words = q.toLowerCase().split(/\s+/).filter((w) => w.length > 2).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").slice(0, 6));
  let html = esc(text);
  if (words.length) html = html.replace(new RegExp(`(${words.join("|")})[\\wа-яёәғқңөұүһі]*`, "gi"), "<mark>$&</mark>");
  return html;
}
async function runSearch() {
  const q = $("#search-input").value.trim();
  const box = $("#search-results");
  if (q.length < 2) { box.innerHTML = `<div class="empty-state">${icon("search")}<p>${t("search_hint")}</p></div>`; return; }
  const params = new URLSearchParams({ q, limit: 8 }); if (state.searchCat) params.set("category", state.searchCat);
  try {
    const results = await api(`/api/search?${params}`);
    box.innerHTML = results.length ? results.map((r, i) =>
      `<button class="result" style="animation-delay:${i * 50}ms" data-result='${esc(JSON.stringify(r))}'>
        <div class="r-top"><span class="tag">${esc(r.category)}</span><span class="score">${Math.round(r.score * 100)}%</span></div>
        <h3>${esc(r.document)}</h3><div class="r-sec">${esc(r.section)}</div><p>${highlight(r.snippet, q)}</p></button>`).join("")
      : `<div class="empty-state">${icon("search")}<p>${t("no_results")}</p></div>`;
  } catch { box.innerHTML = `<div class="empty-state"><p>${t("error_net")}</p></div>`; }
}
$("#search-results").addEventListener("click", (e) => {
  const b = e.target.closest("[data-result]"); if (!b) return;
  const r = JSON.parse(b.dataset.result); openSheet({ ...r, n: 1 });
});

/* ---------------- FAQ ---------------- */
function renderFaq() {
  $("#faq-list").innerHTML = state.faq.map((cat, i) =>
    `<div class="faq-cat" id="faq-${cat.id}" style="animation-delay:${i * 60}ms">
      <button class="faq-cat-head" data-toggle="${cat.id}"><span class="ico tone-${i % 5}">${icon(cat.icon)}</span>${esc(faqTitle(cat))}
        <span class="count">${cat.questions.length} ${t("questions")}</span>${icon("chev")}</button>
      <div class="faq-qs"><div>${cat.questions.map((q) => `<button class="faq-q" data-ask="${esc(faqQuestion(q))}">${esc(faqQuestion(q))}${icon("spark")}</button>`).join("")}</div></div>
    </div>`).join("");
}
function openFaqCat(id) { const el = document.getElementById(`faq-${id}`); if (el) { el.classList.add("open"); el.scrollIntoView({ behavior: "smooth", block: "center" }); } }
$("#faq-list").addEventListener("click", (e) => {
  const b = e.target.closest("[data-toggle]"); if (b) document.getElementById(`faq-${b.dataset.toggle}`).classList.toggle("open");
});

/* ---------------- admin ---------------- */
$("#admin-login").addEventListener("submit", async (e) => {
  e.preventDefault(); state.adminToken = $("#admin-token").value.trim(); await loadAdmin();
});
async function loadAdmin() {
  const headers = state.adminToken ? { "X-Admin-Token": state.adminToken } : {};
  try {
    const [a, docs] = await Promise.all([api("/api/admin/analytics", { headers }), api("/api/documents")]);
    if (state.adminToken) sessionStorage.setItem("hub.admin", state.adminToken);
    $("#admin-error").classList.add("hidden"); $("#admin-login").classList.add("hidden"); $("#admin-panel").classList.remove("hidden");
    const metric = (label, value, ratio) => `<div class="metric"><small>${label}</small><b>${value}</b>${ratio != null ? `<div class="bar"><i data-w="${Math.round(ratio * 100)}"></i></div>` : ""}</div>`;
    $("#metrics").innerHTML = metric(t("m_total"), a.total_queries) + metric(t("m_answered"), `${Math.round(a.answered_rate * 100)}%`, a.answered_rate)
      + metric(t("m_helpful"), `${Math.round(a.helpful_rate * 100)}%`, a.helpful_rate) + metric(t("m_latency"), `${a.avg_latency_ms} ms`);
    requestAnimationFrame(() => $$("#metrics .bar i").forEach((i) => { i.style.width = i.dataset.w + "%"; }));
    $("#top-q").innerHTML = a.top_queries.map((q) => `<li>${esc(q.query)} <span>× ${q.times}</span></li>`).join("") || "<li class='muted'>—</li>";
    $("#unanswered-q").innerHTML = a.unanswered_queries.map((q) => `<li>${esc(q.query)} <span>${esc(q.created_at)}</span></li>`).join("") || "<li class='muted'>—</li>";
    $("#doc-list").innerHTML = docs.map((d) => `<div class="doc-row">${icon("doc")}<span>${esc(d.title)}<br><small>${esc(d.category)}</small></span><a href="${esc(d.source_url)}" target="_blank" rel="noopener">${icon("ext")}</a></div>`).join("");
    $("#cat-options").innerHTML = state.categories.map((c) => `<option value="${esc(c.name)}">`).join("");
  } catch (err) {
    sessionStorage.removeItem("hub.admin"); state.adminToken = "";
    $("#admin-login").classList.remove("hidden"); $("#admin-panel").classList.add("hidden");
    if (err.status === 401) $("#admin-error").classList.remove("hidden");
  }
}
$("#doc-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = { title: $("#doc-title").value, category: $("#doc-category").value, source_url: $("#doc-url").value, body: $("#doc-body").value };
  try {
    await api("/api/admin/documents", { method: "POST", headers: state.adminToken ? { "X-Admin-Token": state.adminToken } : {}, body: JSON.stringify(body) });
    $("#doc-msg").textContent = t("doc_added"); e.target.reset(); await init(false); await loadAdmin();
  } catch (err) { $("#doc-msg").textContent = err.status === 409 ? "409: title already exists" : t("error_net"); }
});

/* ---------------- account: sign-in with the SDU Google account ---------------- */
const initials = (name) => (name || "?").split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();
const avatarHtml = (u) => (u.picture ? `<img src="${esc(u.picture)}" alt="" referrerpolicy="no-referrer">` : `<b>${esc(initials(u.name))}</b>`);
function renderAccount() {
  const u = state.user;
  $("#hero-avatar").innerHTML = u ? avatarHtml(u) : icon("user");
  $("#hero-avatar").classList.toggle("signed", !!u);
  $("#side-user").innerHTML = u
    ? `<span class="avatar">${avatarHtml(u)}</span><span class="uc-text">${esc(u.name)}<small>${esc(u.email)}</small></span>`
    : `<span class="avatar">${icon("user")}</span><span class="uc-text">${t("sign_in_short")}<small>@sdu.edu.kz</small></span>`;
  $(".hero-hi").textContent = u ? t("hero_hi_name", { name: u.name.split(" ")[0] }) : t("hero_hi");
  $("#account-out").classList.toggle("hidden", !!u);
  $("#account-in").classList.toggle("hidden", !u);
  if (u) {
    $("#profile-avatar").innerHTML = avatarHtml(u);
    $("#profile-name").textContent = u.name;
    $("#profile-email").textContent = u.email;
    $("#profile-role").textContent = t(u.is_admin ? "role_admin" : "role_student");
    $("#admin-link").classList.toggle("hidden", !u.is_admin);
  }
  $("#login-off").classList.toggle("hidden", !!state.health?.auth?.google_client_id);
}
let gsiReady = false;
function renderGoogleButton() {
  const clientId = state.health?.auth?.google_client_id;
  if (!clientId || state.user) return;
  if (!window.google?.accounts?.id) { setTimeout(renderGoogleButton, 300); return; } // the script loads async
  if (!gsiReady) {
    google.accounts.id.initialize({ client_id: clientId, callback: onGoogleCredential, hd: state.health.auth.domain, ux_mode: "popup" });
    gsiReady = true;
  }
  const box = $("#gsi-btn"); box.innerHTML = "";
  google.accounts.id.renderButton(box, { theme: "filled_blue", size: "large", shape: "pill", text: "signin_with",
    width: Math.min(320, box.clientWidth || 320), locale: state.lang === "kk" ? "kk" : state.lang });
}
async function onGoogleCredential(resp) {
  const err = $("#login-error"); err.classList.add("hidden");
  try {
    state.user = await api("/api/auth/google", { method: "POST", body: JSON.stringify({ credential: resp.credential }) });
  } catch (e) {
    err.textContent = t(e.status === 403 ? "login_domain" : "login_failed"); err.classList.remove("hidden");
    return;
  }
  await afterSignIn();
  toast(t("welcome", { name: state.user.name }));
}
async function afterSignIn() {
  // move conversations from this browser into the account, then use the account copy
  const local = loadLocalHistory();
  for (const conv of local.slice(0, 30)) { try { await putConversation(conv); } catch { /* keep going */ } }
  if (local.length) localStorage.removeItem(HKEY);
  try { await loadServerHistory(); } catch { state.serverHistory = []; }
  renderAccount(); renderHistory();
}
$("#logout-btn").addEventListener("click", async () => {
  try { await api("/api/auth/logout", { method: "POST" }); } catch { /* the cookie expires anyway */ }
  window.google?.accounts?.id?.disableAutoSelect?.();
  state.user = null; state.serverHistory = []; resetChat();
  renderAccount(); renderHistory(); show("home"); toast(t("logged_out"));
});

/* ---------------- init ---------------- */
async function init(route = true) {
  try {
    const [health, faq, categories] = await Promise.all([api("/api/health"), api("/api/faq"), api("/api/categories")]);
    Object.assign(state, { health, faq, categories });
  } catch { /* offline: the shell still renders */ }
  if (route) {
    try { state.user = await api("/api/me"); if (state.user) await afterSignIn(); } catch { state.user = null; }
  }
  applyLang();
  if (route) show(location.hash.slice(1) || "home", { push: false });
}
init();
if ("serviceWorker" in navigator) window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
