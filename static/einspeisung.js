/* Einspeisung: Kurzschlussstrom aus Verteiltrafo (+ optionalem Speisekabel). */
(function () {
  "use strict";
  const DATA = window.ES_TRAFOS || {};
  const TRAFOS = DATA.trafos || [];
  const KVA = DATA.kva_liste || [];

  function fmt(v, dez) {
    if (v === null || v === undefined || v === "") return "–";
    return Number(v).toLocaleString("de-CH", { minimumFractionDigits: dez, maximumFractionDigits: dez });
  }
  function kA(a, dez) { return a == null ? "–" : fmt(a / 1000, dez === undefined ? 2 : dez) + " kA"; }
  function form() { return document.getElementById("es-form"); }

  let timer = null;
  function recalc() { clearTimeout(timer); timer = setTimeout(doCalc, 150); }

  function daten() {
    const d = {};
    form().querySelectorAll("input,select").forEach((i) => { d[i.name] = i.value; });
    return d;
  }

  function ikLink(url, ikAnfang) {
    const p = new URLSearchParams();
    if (ikAnfang != null) p.set("ik_anfang", Math.round(ikAnfang));
    return url + "?" + p.toString();
  }

  function doCalc() {
    const d = daten();
    fetch("/rechner/einspeisung/api", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(d),
    }).then((r) => r.json()).then(render).catch(() => {});
  }

  function render(r) {
    const ziel = document.getElementById("es-ergebnis");
    if (!r || r.fehler) {
      ziel.innerHTML = r && r.fehler ? `<div class="alert alert-warning py-2 small mb-0">⚠ ${r.fehler}</div>` : "";
      return;
    }
    const t = r.trafo;
    const hatKabel = !!r.kabel;
    const anzahl = r.anzahl || 1;
    const kvaLabel = (anzahl > 1 ? anzahl + "× " : "") + t.kva;
    // "IK am Anfang" für die Weitergabe: nach Kabel, sonst am Trafo
    const ikAnfang = hatKabel ? r.ik1_a : r.ik1_trafo_a;

    let kabelBlock = "";
    if (hatKabel) {
      kabelBlock = `
        <div class="col-6 col-lg-3"><div class="border rounded border-primary p-2 h-100">
          <div class="text-muted small">An Hauptverteilung (nach Kabel)</div>
          <div class="fs-5 fw-bold">${kA(r.ik3_a)}</div>
          <div class="text-muted small">3-polig · 1-polig ${kA(r.ik1_a)}</div>
        </div></div>`;
    }

    ziel.innerHTML = `
      <div class="row g-2">
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Trafo ${kvaLabel} kVA · I<sub>N</sub>${r.quelle === "eigen" ? ' <span class="badge bg-info text-dark">eigene Daten</span>' : ""}</div>
          <div class="fs-5 fw-bold">${fmt(t.in_a * anzahl, 0)} A</div>
          <div class="text-muted small">${anzahl > 1 ? fmt(t.in_a, 0) + " A je Trafo · " : ""}u<sub>K</sub> ${fmt(t.uk_prozent, 1)} % · Z<sub>T</sub> ${fmt(t.zt_mohm / anzahl, 2)} mΩ${anzahl > 1 ? " (" + anzahl + " ∥)" : ""}</div>
          <div class="text-muted small">R<sub>T</sub> ${fmt(t.rt_mohm / anzahl, 2)} · X<sub>T</sub> ${fmt(t.xt_mohm / anzahl, 2)} mΩ</div>
        </div></div>
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Kurzschluss am Speisepunkt${anzahl > 1 ? " (Sammelschiene)" : " (Trafo-Klemmbrett)"}</div>
          <div class="fs-5 fw-bold">${kA(r.ik3_trafo_a)}</div>
          <div class="text-muted small">3-polig · 2-pol ${kA(r.ik2_trafo_a)} · 1-pol ${kA(r.ik1_trafo_a)}</div>
        </div></div>
        ${kabelBlock}
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Impedanz gesamt ${hatKabel ? "(mit Kabel)" : "(Trafo)"}</div>
          <div class="small mt-1">R ${fmt(r.r_ges_mohm, 2)} mΩ · X ${fmt(r.x_ges_mohm, 2)} mΩ</div>
          <div class="small">Z ${fmt(r.z_ges_mohm, 2)} mΩ</div>
        </div></div>
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Als IK am Anfang (${kA(ikAnfang, 2)})</div>
          <a class="btn btn-sm btn-outline-secondary w-100 mt-1" target="_blank" href="${ikLink(IK_URL, ikAnfang)}">⚡ IK-Rechner</a>
          <a class="btn btn-sm btn-outline-primary w-100 mt-1" target="_blank" href="${ikLink(LEITUNG_URL, ikAnfang)}">✅ Leitung prüfen</a>
        </div></div>
      </div>`;
  }

  function baueTabelle() {
    const t = document.getElementById("es-tabelle");
    let head = `<thead><tr>
      <th>kVA</th><th>I<sub>N</sub> A</th><th>u<sub>K</sub> %</th>
      <th>R<sub>T</sub> mΩ</th><th>X<sub>T</sub> mΩ</th><th>Z<sub>T</sub> mΩ</th>
      <th>I<sub>k1</sub> kA</th><th>I<sub>k2</sub> kA</th><th>I<sub>k3</sub> kA</th>
      <th>P<sub>0</sub> W</th><th>P<sub>Cu</sub> W</th></tr></thead>`;
    let body = "<tbody>";
    TRAFOS.forEach((r) => {
      body += `<tr><td class="fw-semibold">${r.kva}</td><td>${fmt(r.in_a, 0)}</td><td>${fmt(r.uk_prozent, 0)}</td>
        <td>${fmt(r.rt_mohm, 2)}</td><td>${fmt(r.xt_mohm, 2)}</td><td>${fmt(r.zt_mohm, 2)}</td>
        <td class="text-danger fw-semibold">${fmt(r.ik1_ka, 2)}</td><td>${fmt(r.ik2_ka, 2)}</td>
        <td class="text-danger fw-semibold">${fmt(r.ik3_ka, 2)}</td>
        <td>${fmt(r.p0_w, 0)}</td><td>${fmt(r.pcu_w, 0)}</td></tr>`;
    });
    body += "</tbody>";
    t.innerHTML = head + body;
  }

  document.addEventListener("DOMContentLoaded", function () {
    const sel = form().querySelector('[name="kva"]');
    sel.innerHTML = KVA.map((k) => `<option value="${k}"${k === 630 ? " selected" : ""}>${k} kVA</option>`).join("");
    baueTabelle();
    form().querySelectorAll("input,select").forEach((i) => {
      i.addEventListener("input", recalc);
      i.addEventListener("change", recalc);
    });
    recalc();
  });
})();
