// Front-end logic of the SDU Process Knowledge Hub (no frameworks, plain JavaScript).
const $ = (id) => document.getElementById(id);

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, options = {}) {
  const res = await fetch(path, { ...options, headers: { "Content-Type": "application/json", ...(options.headers || {}) } });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join("; ") : data.detail;
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return data;
}

// ---------- tabs ----------
document.querySelectorAll(".tab").forEach((btn) =>
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
    ["ask", "search", "admin"].forEach((name) => $("panel-" + name).classList.toggle("hidden", name !== btn.dataset.tab));
  })
);

// ---------- categories and suggestions ----------
async function init() {
  const [categories, suggestions] = await Promise.all([api("/api/categories"), api("/api/suggestions")]);
  for (const select of [$("ask-category"), $("search-category")]) {
    categories.forEach((c) => select.insertAdjacentHTML("beforeend", `<option value="${esc(c.name)}">${esc(c.name)} (${c.documents})</option>`));
  }
  $("chips").innerHTML = suggestions.map((q) => `<button type="button" class="chip">${esc(q)}</button>`).join("");
  document.querySelectorAll(".chip").forEach((chip) =>
    chip.addEventListener("click", () => { $("ask-input").value = chip.textContent; $("ask-form").requestSubmit(); })
  );
}

// ---------- ask ----------
function renderAnswer(data) {
  const answerHtml = esc(data.answer).replace(/\[(\d+)\]/g, '<a class="cite" href="#src-$1">[$1]</a>');
  const badge = data.answered
    ? `<span class="badge ok">Answered from sources</span>`
    : `<span class="badge warn">No reliable answer found</span>`;
  const sources = data.citations.map((c) => `
    <div class="source" id="src-${c.n}">
      <div class="name">[${c.n}] <a href="${esc(c.url)}" target="_blank" rel="noopener">${esc(c.document)}</a></div>
      <div class="sec">${esc(c.category)} &middot; section: ${esc(c.section)}</div>
      <p>${esc(c.snippet)}</p>
    </div>`).join("");
  const feedback = `
    <div class="feedback" id="feedback-box">
      <span>Was this answer helpful?</span>
      <button data-v="1" id="fb-yes">Yes</button><button data-v="0" id="fb-no">No</button>
    </div>`;
  $("answer-area").innerHTML = `
    <div class="card" id="answer-card">
      <div class="answer" id="answer-text">${answerHtml}</div>
      <div class="meta">${badge}<span>confidence ${(data.confidence * 100).toFixed(0)}%</span><span>${data.latency_ms} ms</span></div>
      ${data.answered ? `<div class="sources"><h3>Sources</h3>${sources}</div>` : ""}
      ${feedback}
    </div>`;
  document.querySelectorAll("#feedback-box button").forEach((b) =>
    b.addEventListener("click", async () => {
      await api("/api/feedback", { method: "POST", body: JSON.stringify({ query_id: data.query_id, helpful: b.dataset.v === "1" }) });
      $("feedback-box").innerHTML = "<span>Thank you for your feedback!</span>";
    })
  );
}

$("ask-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = $("ask-input").value.trim();
  if (query.length < 2) return;
  $("ask-btn").disabled = true;
  $("answer-area").innerHTML = '<div class="spinner">Searching the documents...</div>';
  try {
    renderAnswer(await api("/api/ask", { method: "POST", body: JSON.stringify({ query, category: $("ask-category").value || null }) }));
  } catch (err) {
    $("answer-area").innerHTML = `<div class="card">Error: ${esc(err.message)}</div>`;
  } finally {
    $("ask-btn").disabled = false;
  }
});

// ---------- search ----------
$("search-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const q = $("search-input").value.trim();
  if (q.length < 2) return;
  const params = new URLSearchParams({ q, limit: 8 });
  if ($("search-category").value) params.set("category", $("search-category").value);
  $("search-results").innerHTML = '<div class="spinner">Searching...</div>';
  try {
    const results = await api("/api/search?" + params);
    $("search-results").innerHTML = results.length
      ? results.map((r) => `
        <div class="card result">
          <div class="name"><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.document)}</a></div>
          <div class="sec">${esc(r.category)} &middot; section: ${esc(r.section)} &middot; relevance ${(r.score * 100).toFixed(0)}%</div>
          <p>${esc(r.snippet)}</p>
          <button type="button" class="full-btn" data-slug="${esc(r.slug)}">Show full document</button>
          <div class="fulltext hidden"></div>
        </div>`).join("")
      : '<div class="card" id="no-results">No documents found for this query.</div>';
    document.querySelectorAll(".full-btn").forEach((btn) =>
      btn.addEventListener("click", async () => {
        const box = btn.nextElementSibling;
        if (!box.classList.contains("hidden")) { box.classList.add("hidden"); btn.textContent = "Show full document"; return; }
        const doc = await api("/api/documents/" + btn.dataset.slug);
        box.innerHTML = `<pre>${esc(doc.body)}</pre><div class="sec">Source: <a href="${esc(doc.source_url)}" target="_blank" rel="noopener">${esc(doc.source_url)}</a> &middot; ${esc(doc.source_note)}</div>`;
        box.classList.remove("hidden");
        btn.textContent = "Hide full document";
      })
    );
  } catch (err) {
    $("search-results").innerHTML = `<div class="card">Error: ${esc(err.message)}</div>`;
  }
});

// ---------- admin ----------
const adminHeaders = () => ({ "X-Admin-Token": $("admin-token").value });

$("load-analytics").addEventListener("click", async () => {
  try {
    const a = await api("/api/admin/analytics", { headers: adminHeaders() });
    const rows = (list, key) => list.map((r) => `<tr><td>${esc(r.query)}</td><td>${esc(r[key])}</td></tr>`).join("") || "<tr><td colspan=2>-</td></tr>";
    $("analytics").innerHTML = `
      <div class="stats">
        <div class="stat"><b>${a.total_queries}</b>questions</div>
        <div class="stat"><b>${(a.answered_rate * 100).toFixed(0)}%</b>answered</div>
        <div class="stat"><b>${(a.helpful_rate * 100).toFixed(0)}%</b>helpful</div>
        <div class="stat"><b>${a.avg_latency_ms} ms</b>avg time</div>
      </div>
      <table><tr><th>Top questions</th><th>Times</th></tr>${rows(a.top_queries, "times")}</table>
      <table><tr><th>Unanswered questions (add documents!)</th><th>When</th></tr>${rows(a.unanswered_queries, "created_at")}</table>`;
  } catch (err) {
    $("analytics").innerHTML = `<div class="msg">${esc(err.message)}</div>`;
  }
});

$("add-doc").addEventListener("click", async () => {
  try {
    const body = { title: $("doc-title").value, category: $("doc-category").value, source_url: $("doc-url").value, body: $("doc-body").value };
    const r = await api("/api/admin/documents", { method: "POST", headers: adminHeaders(), body: JSON.stringify(body) });
    $("admin-msg").textContent = `Document added (${r.slug}). The index now has ${r.chunks} chunks.`;
  } catch (err) {
    $("admin-msg").textContent = err.message;
  }
});

init();
