/* Motoren-Richtwerte: Lookup (13.18) + IE3-Detailtabellen (30.18). */
(function () {
  "use strict";
  const M = window.MOTOREN || {};
  const ABS = M.absicherung || [];
  const SPANNUNGEN = M.absicherung_spannungen || [230, 400, 500, 690];

  function fmt(v, dez) {
    if (v === null || v === undefined || v === "") return "–";
    return Number(v).toLocaleString("de-CH", { minimumFractionDigits: dez, maximumFractionDigits: dez });
  }
  function el(id) { return document.getElementById(id); }

  // --- Auswahl-Dropdowns füllen ---------------------------------------------
  function fuelleKw() {
    const sel = el("mo-kw");
    sel.innerHTML = ABS.map((z) => `<option value="${z.kw}">${z.kw} kW</option>`).join("");
  }
  function fuelleSpannung() {
    const sel = el("mo-u");
    sel.innerHTML = SPANNUNGEN.map((u) => `<option value="${u}"${u === 400 ? " selected" : ""}>${u} V</option>`).join("");
  }

  function aktuelleZeile() {
    const kw = parseFloat(el("mo-kw").value);
    return ABS.find((z) => z.kw === kw);
  }

  function linkParams(inA, sicherung, sd) {
    // In -> Betriebsstrom, empfohlene gG-Sicherung -> Schutzorgan (NH gG/gL)
    const p = new URLSearchParams();
    if (inA != null) p.set("betriebsstrom", inA);
    p.set("typ", "nh");
    if (sicherung != null) p.set("nennstrom", sicherung);
    return p;
  }

  function zeigeErgebnis() {
    const z = aktuelleZeile();
    const u = parseInt(el("mo-u").value, 10);
    const ziel = el("mo-ergebnis");
    if (!z) { ziel.innerHTML = ""; return; }
    const d = z.spannungen[u];
    if (!d) {
      ziel.innerHTML = `<div class="alert alert-secondary py-2 small mb-0">Für ${z.kw} kW ist bei ${u} V kein Richtwert hinterlegt (zu kleine Leistung für diese Spannung).</div>`;
      return;
    }
    const pDirekt = linkParams(d.in_a, d.sicherung_direkt_a);
    const pSD = linkParams(d.in_a, d.sicherung_stern_dreieck_a);
    ziel.innerHTML = `
      <div class="row g-2">
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Bemessungsstrom I<sub>N</sub></div>
          <div class="fs-5 fw-bold">${fmt(d.in_a, d.in_a < 10 ? 1 : 0)} A</div>
          <div class="text-muted small">cosφ ${fmt(z.cos_phi, 2)} · η ${fmt(z.eta_prozent, 0)} %</div>
        </div></div>
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Sicherung Direktanlauf</div>
          <div class="fs-5 fw-bold">${fmt(d.sicherung_direkt_a, 0)} A</div>
          <div class="text-muted small">gG/gL · I<sub>A</sub> ≤ 6·I<sub>N</sub></div>
        </div></div>
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Sicherung Stern-Dreieck</div>
          <div class="fs-5 fw-bold">${d.sicherung_stern_dreieck_a != null ? fmt(d.sicherung_stern_dreieck_a, 0) + " A" : "–"}</div>
          <div class="text-muted small">gG/gL · I<sub>A</sub> ≤ 2·I<sub>N</sub></div>
        </div></div>
        <div class="col-6 col-lg-3"><div class="border rounded p-2 h-100">
          <div class="text-muted small">Übernehmen (Direktanlauf)</div>
          <a class="btn btn-sm btn-outline-primary w-100 mt-1" target="_blank" href="${LEITUNG_URL}?${pDirekt.toString()}">✅ Leitung prüfen</a>
          <a class="btn btn-sm btn-outline-secondary w-100 mt-1" target="_blank" href="${IK_URL}?${pDirekt.toString()}">⚡ IK-Rechner</a>
        </div></div>
      </div>`;
  }

  // --- Gesamttabelle Absicherung --------------------------------------------
  function baueAbsTabelle() {
    const t = el("mo-tab-abs");
    let head = `<thead><tr><th rowspan="2">kW</th><th rowspan="2">cosφ</th><th rowspan="2">η&nbsp;%</th>`;
    SPANNUNGEN.forEach((u) => { head += `<th colspan="3" class="text-center">${u} V</th>`; });
    head += `</tr><tr>`;
    SPANNUNGEN.forEach(() => { head += `<th>I<sub>N</sub></th><th>dir.</th><th>⅄/Δ</th>`; });
    head += `</tr></thead>`;
    let body = "<tbody>";
    ABS.forEach((z) => {
      body += `<tr><td class="fw-semibold">${z.kw}</td><td>${fmt(z.cos_phi, 2)}</td><td>${fmt(z.eta_prozent, 0)}</td>`;
      SPANNUNGEN.forEach((u) => {
        const d = z.spannungen[u];
        if (!d) { body += `<td></td><td></td><td></td>`; return; }
        body += `<td class="text-danger fw-semibold">${fmt(d.in_a, d.in_a < 10 ? 1 : 0)}</td><td>${fmt(d.sicherung_direkt_a, 0)}</td><td>${d.sicherung_stern_dreieck_a != null ? fmt(d.sicherung_stern_dreieck_a, 0) : ""}</td>`;
      });
      body += "</tr>";
    });
    body += "</tbody>";
    t.innerHTML = head + body;
  }

  // --- IE3-Detailtabelle -----------------------------------------------------
  function baueIE3(speed) {
    const t = el("mo-tab-ie3");
    const rows = (M.ie3 || {})[speed] || [];
    let head = `<thead><tr>
      <th>P<sub>N</sub> kW</th><th>n<sub>N</sub> 1/min</th><th>I<sub>N</sub> A</th>
      <th>cosφ</th><th>η&nbsp;%</th><th>M<sub>N</sub> Nm</th><th>M<sub>A</sub>/M<sub>N</sub></th>
      <th>I<sub>A</sub>/I<sub>N</sub></th><th>m&nbsp;kg</th></tr></thead>`;
    let body = "<tbody>";
    rows.forEach((r) => {
      body += `<tr><td class="fw-semibold">${r.pn_kw}</td><td>${fmt(r.nn_1min, 0)}</td>
        <td class="text-danger fw-semibold">${fmt(r.in_a, r.in_a < 10 ? 2 : 1)}</td>
        <td>${fmt(r.cos_phi, 2)}</td><td>${fmt(r.eta_prozent, 1)}</td><td>${fmt(r.mn_nm, 1)}</td>
        <td>${fmt(r.ma_mn, 1)}</td><td>${fmt(r.ia_in, 1)}</td><td>${fmt(r.masse_kg, 1)}</td></tr>`;
    });
    body += "</tbody>";
    t.innerHTML = head + body;
  }

  // --- Init ------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", function () {
    fuelleKw();
    fuelleSpannung();
    baueAbsTabelle();
    baueIE3("1500");
    el("mo-kw").addEventListener("change", zeigeErgebnis);
    el("mo-u").addEventListener("change", zeigeErgebnis);
    document.querySelectorAll("[data-speed]").forEach((b) => {
      b.addEventListener("click", function () {
        document.querySelectorAll("[data-speed]").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        baueIE3(b.getAttribute("data-speed"));
      });
    });
    zeigeErgebnis();
  });
})();
