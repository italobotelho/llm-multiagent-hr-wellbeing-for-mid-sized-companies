/* Dashboards do SinergIA (Chart.js). Cores por papel, validadas para daltonismo (claro e escuro):
   série 1 violeta da marca, 2 laranja, 3 aqua. Barras finas (≤ 24 px) com cantos de 4 px na ponta, linhas de 2 px,
   grade discreta, tooltip em toda marca. Uma série = sem legenda (o título nomeia); 2+ séries = legenda. */
(function () {
  var CORES = { claro: ["#7C3AED", "#eb6834", "#1baf7a"], escuro: ["#9085e9", "#d95926", "#199e70"] };
  var graficos = [];
  function escuro() { return document.documentElement.classList.contains("dark"); }
  function fmt(v, unidade) {
    if (v === null || v === undefined) return "menos de 5";
    var n = Number(v).toLocaleString("pt-BR", { maximumFractionDigits: 2 });
    return unidade === "%" ? n + "%" : n + (unidade ? " " + unidade : "");
  }
  function desenhar() {
    var el = document.getElementById("dados-graficos");
    if (!el || !window.Chart) return;
    graficos.forEach(function (g) { g.destroy(); }); graficos = [];
    var dados = JSON.parse(el.textContent), esc = escuro(), cores = esc ? CORES.escuro : CORES.claro;
    var texto = esc ? "#cbd5e1" : "#475569", grade = esc ? "rgba(148,163,184,0.15)" : "rgba(15,23,42,0.07)", fundo = esc ? "#1e293b" : "#ffffff";
    Chart.defaults.font.family = "Inter, system-ui, sans-serif"; Chart.defaults.color = texto;
    dados.forEach(function (g) {
      var canvas = document.querySelector('[data-grafico="' + g.id + '"]');
      if (!canvas) return;
      var linha = g.tipo === "line", h = g.horizontal;
      var datasets = g.series.map(function (s, i) {
        var cor = cores[i % cores.length];
        return linha ? { label: s.nome, data: s.valores, borderColor: cor, backgroundColor: cor, borderWidth: 2, tension: 0.25,
                         pointRadius: 4, pointHoverRadius: 6, pointBorderColor: fundo, pointBorderWidth: 2, spanGaps: false }
                     : { label: s.nome, data: s.valores, backgroundColor: cor, maxBarThickness: 24, borderRadius: { topLeft: h ? 0 : 4, topRight: 4, bottomRight: h ? 4 : 0, bottomLeft: 0 },
                         borderSkipped: "start", borderColor: fundo, borderWidth: g.series.length > 1 ? 2 : 0 };
      });
      var eixoValor = { beginAtZero: true, grid: { color: grade }, border: { display: false },
                        ticks: { callback: function (v) { return fmt(v, g.unidade === "%" ? "%" : ""); } } };
      var eixoCat = { grid: { display: false }, border: { color: grade } };
      graficos.push(new Chart(canvas, {
        type: linha ? "line" : "bar",
        data: { labels: g.rotulos, datasets: datasets },
        options: {
          responsive: true, maintainAspectRatio: false, indexAxis: h ? "y" : "x", animation: { duration: 300 },
          interaction: linha ? { mode: "index", intersect: false } : { mode: "nearest", intersect: true },
          scales: h ? { x: eixoValor, y: eixoCat } : { x: eixoCat, y: eixoValor },
          plugins: {
            legend: { display: g.series.length > 1, position: "top", align: "start", labels: { boxWidth: 12, boxHeight: 12, usePointStyle: true } },
            tooltip: { backgroundColor: esc ? "#0f172a" : "#0f172a", padding: 10, cornerRadius: 10,
                       callbacks: { label: function (c) { return (g.series.length > 1 ? c.dataset.label + ": " : "") + fmt(c.raw, g.unidade); } } }
          }
        }
      }));
    });
  }
  document.addEventListener("DOMContentLoaded", desenhar);
  new MutationObserver(desenhar).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  document.addEventListener("change", function (e) {
    var f = e.target.closest("form[data-auto-enviar]");
    if (f) { if (e.target.name === "area") { var s = f.querySelector("[name=setor]"); if (s) s.value = ""; } f.submit(); }
  });
})();
