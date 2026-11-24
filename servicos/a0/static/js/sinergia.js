/* SinergIA — comportamentos comuns do frontend (A0 e consoles dos agentes).
   - toasts: o servidor manda o cabeçalho HX-Trigger {"aviso": {"tipo": "ok"|"erro"|"info", "texto": "..."}}
   - CSRF: o token da página (meta csrf-token) vai em todo pedido do HTMX
   - modo escuro: classe "dark" no <html>, lembrada no navegador */
(function () {
  function toast(tipo, texto) {
    var area = document.getElementById("toasts");
    if (!area) return;
    var cores = { ok: "bg-emerald-600", erro: "bg-red-600", info: "bg-slate-800" };
    var el = document.createElement("div");
    el.setAttribute("role", "status");
    el.className = "pointer-events-auto rounded-xl px-4 py-3 text-sm font-medium text-white shadow-lg transition " + (cores[tipo] || cores.info);
    el.textContent = texto;
    area.appendChild(el);
    setTimeout(function () { el.style.opacity = "0"; setTimeout(function () { el.remove(); }, 300); }, tipo === "erro" ? 7000 : 3500);
  }
  window.sinergiaToast = toast;
  document.addEventListener("aviso", function (e) { toast(e.detail.tipo, e.detail.texto); });
  document.addEventListener("htmx:configRequest", function (e) {
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta) e.detail.headers["X-CSRF-Token"] = meta.content;
  });
  document.addEventListener("htmx:responseError", function (e) {
    var msg = e.detail.xhr.getResponseHeader("X-Mensagem");
    toast("erro", msg ? decodeURIComponent(msg) : "Algo deu errado (" + e.detail.xhr.status + "). Tente de novo.");
  });
  document.addEventListener("htmx:sendError", function () { toast("erro", "Sem conexão com o servidor."); });
  try { if (localStorage.getItem("sinergia-tema") === "escuro") document.documentElement.classList.add("dark"); } catch (e) {}
  window.sinergiaTema = function () {
    var escuro = document.documentElement.classList.toggle("dark");
    try { localStorage.setItem("sinergia-tema", escuro ? "escuro" : "claro"); } catch (e) {}
  };
  function lateral(abrir) {
    var l = document.querySelector("[data-lateral]"), f = document.querySelector("[data-fundo-lateral]");
    if (!l) return;
    l.classList.toggle("hidden", !abrir); l.classList.toggle("flex", abrir); if (f) f.classList.toggle("hidden", !abrir);
  }
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("template[data-toast]").forEach(function (t) { toast(t.getAttribute("data-toast"), t.content.textContent.trim()); });
  });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") lateral(false); });
  document.addEventListener("click", function (e) {
    if (e.target.closest("[data-abrir-lateral]")) lateral(true);
    if (e.target.closest("[data-fundo-lateral]")) lateral(false);
    var b = e.target.closest("[data-copiar]");
    if (b) { navigator.clipboard && navigator.clipboard.writeText(b.getAttribute("data-copiar")); toast("ok", "Copiado"); }
    var t = e.target.closest("[data-tema]");
    if (t) window.sinergiaTema();
  });
})();
