/* Leitung prüfen ("Rückrechner"). Erwartet window.LT_OPTIONS. */
(function () {
  "use strict";
  const OPT = window.LT_OPTIONS || {};

  function fmt(v, dez) {
    if (v === null || v === undefined || v === "") return "–";
    return Number(v).toLocaleString("de-CH", { minimumFractionDigits: dez, maximumFractionDigits: dez });
  }
  function form() { return document.getElementById("lt-form"); }

  let timer = null;
  function recalc() { clearTimeout(timer); timer = setTimeout(doCalc, 150); }

  function fuelleNennstrom() {
    const zeit = form().querySelector('[name="abschaltzeit"]').value;
    const sel = form().querySelector('[name="nennstrom"]');
    const liste = (OPT.nennstroeme_je_zeit || {})[String(Number(zeit))] || [];
    const prev = sel.value;
    sel.innerHTML = '<option value="">—</option>' + liste.map((a) => `<option value="${a}">${a} A</option>`).join("");
    if (prev && liste.map(String).includes(String(prev))) sel.value = prev;
  }

  function toggles() {
    const va = form().querySelector('[name="verlegeart"]').value;
    const leiterSel = form().querySelector('[name="leiter"]');
    const nur3 = (OPT.verlegeart_nur_3l || []).includes(va);
    if (nur3) { leiterSel.value = "3"; leiterSel.disabled = true; }
    else { leiterSel.disabled = false; }
    const tempLabel = document.getElementById("lt-temp-label");
    if (tempLabel) tempLabel.textContent = (va === "D") ? "Boden [°C]" : "Umgeb. [°C]";
  }

  function doCalc() {
    const daten = {};
    form().querySelectorAll("input,select").forEach((i) => { daten[i.name] = i.value; });
    if (!daten.querschnitt || !daten.laenge || !daten.nennstrom) {
      document.getElementById("lt-ergebnis").innerHTML = "";
      return;
    }
    fetch("/rechner/leitung/api", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(daten),
    }).then((r) => r.json()).then(render).catch(() => {});
  }

  // Ampel-Badge je Bedingung: true = grün, false = rot, null = grau/unbekannt
  function badge(status) {
    if (status === true) return '<span class="badge bg-success">✔ erfüllt</span>';
    if (status === false) return '<span class="badge bg-danger">✖ nicht erfüllt</span>';
    return '<span class="badge bg-secondary">? offen</span>';
  }
  function cardCls(status) {
    if (status === true) return "border-success";
    if (status === false) return "border-danger";
    return "border-secondary";
  }

  function render(d) {
    const ziel = document.getElementById("lt-ergebnis");
    if (!d) { ziel.innerHTML = ""; return; }
    if (d.fehler && d.fehler.length) {
      ziel.innerHTML = '<div class="alert alert-warning py-2">' + d.fehler.map((f) => "⚠ " + f).join("<br>") + "</div>";
      return;
    }
    const b = d.belastbarkeit, s = d.spannungsabfall, a = d.abschaltung, e = d.eingang;

    let gesamt;
    if (d.gesamt === true) gesamt = '<div class="alert alert-success py-2 mb-3"><strong>✔ Leitung erfüllt alle prüfbaren Bedingungen.</strong></div>';
    else if (d.gesamt === false) gesamt = '<div class="alert alert-danger py-2 mb-3"><strong>✖ Leitung NICHT zulässig</strong> — mindestens eine Bedingung verletzt.</div>';
    else gesamt = '<div class="alert alert-secondary py-2 mb-3"><strong>Teilweise bewertet</strong> — für die Abschaltbedingung fehlt der IK am Anfang (siehe unten).</div>';

    // 1) Belastbarkeit
    let c1 = `<div class="col-12 col-lg-4"><div class="border rounded ${cardCls(b.bestanden)} p-2 h-100">
      <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">① Überlastschutz</span>${badge(b.bestanden)}</div>
      <div class="mt-1">Iz = <strong>${fmt(b.iz, 1)} A</strong> ${b.In != null ? (b.iz != null && b.iz >= b.In ? "≥" : "&lt;") : ""} In ${fmt(b.In, 0)} A</div>
      <div class="text-muted small">Tabelle ${fmt(b.i_tabelle, 1)} A · f<sub>T</sub> ${fmt(b.f_temp, 2)} · f<sub>H</sub> ${fmt(b.f_haeufung, 2)} · f ${fmt(b.f_total, 3)}</div>
      ${(b.warnungen || []).map((w) => `<div class="text-warning small mt-1">⚠ ${w}</div>`).join("")}
    </div></div>`;

    // 2) Spannungsabfall
    let c2 = `<div class="col-12 col-lg-4"><div class="border rounded ${cardCls(s.bestanden)} p-2 h-100">
      <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">② Spannungsabfall</span>${badge(s.bestanden)}</div>
      <div class="mt-1"><strong>${fmt(s.uv_prozent_massgeblich, 2)} %</strong> <span class="text-muted small">(${s.bezug})</span> / Grenze ${fmt(s.grenzwert, 1)} %</div>
      <div class="text-muted small">1-ph ${fmt(s.uv_prozent_1ph, 2)} % · 3-ph ${fmt(s.uv_prozent_3ph, 2)} % · bei ${fmt(s.betriebsstrom, 0)} A${s.betriebsstrom_angenommen ? " (= In angen.)" : ""}</div>
    </div></div>`;

    // 3) Abschaltbedingung
    let a_inner;
    if (a.startwert_bekannt && a.bestanden !== null) {
      a_inner = `<div class="mt-1">IK min <strong>${fmt(a.ik_min, 0)} A</strong> ${a.bestanden ? "≥" : "&lt;"} erf. ${fmt(a.erforderlich, 0)} A</div>
        <div class="text-muted small">IK Ende ${fmt(a.ik_ende, 0)} A · ×SF ${fmt(a.sicherheitsfaktor, 2)} · ${a.typ_label} ${fmt(e.abschaltzeit, 1)} s</div>`;
    } else {
      a_inner = `<div class="text-muted small mt-1">${a.hinweis || "Schutzorgan/Nennstrom wählen."}</div>`;
    }
    let c3 = `<div class="col-12 col-lg-4"><div class="border rounded ${cardCls(a.startwert_bekannt ? a.bestanden : null)} p-2 h-100">
      <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">③ Abschaltbedingung</span>${badge(a.startwert_bekannt ? a.bestanden : null)}</div>
      ${a_inner}
    </div></div>`;

    ziel.innerHTML = gesamt + '<div class="row g-2">' + c1 + c2 + c3 + "</div>" +
      `<div class="text-muted small mt-2">Leitung: ${fmt(e.querschnitt, e.querschnitt < 10 ? 1 : 0)} mm² ${e.material_label} · ${fmt(e.laenge, 0)} m · ${e.verlegeart_label}</div>`;
  }

  window.LTRechner = {
    init: function () {
      const fe = form();
      if (!fe) return;
      fuelleNennstrom();
      fe.querySelectorAll("input,select").forEach((i) => {
        i.addEventListener("input", recalc);
        i.addEventListener("change", () => {
          if (i.name === "abschaltzeit") fuelleNennstrom();
          toggles(); recalc();
        });
      });
      toggles();
    },
    // Formular aus einer Werte-Map (z.B. aus Query-Params) vorbelegen — z.B. aus
    // einer Messprotokoll-Zeile heraus aufgerufen. Nennstrom-Optionen hängen von
    // der Abschaltzeit ab, daher erst diese setzen, dann die Liste neu füllen.
    prefill: function (daten) {
      const fe = form();
      if (!fe || !daten) return;
      const zeit = fe.querySelector('[name="abschaltzeit"]');
      if (zeit && daten.abschaltzeit) zeit.value = daten.abschaltzeit;
      fuelleNennstrom();
      Object.keys(daten).forEach((name) => {
        const el = fe.querySelector(`[name="${name}"]`);
        if (el && daten[name] !== undefined && daten[name] !== null) el.value = daten[name];
      });
      toggles();
      recalc();
    },
  };
})();
