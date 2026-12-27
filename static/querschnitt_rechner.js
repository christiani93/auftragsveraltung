/* Querschnitt-Rechner (NIN Strombelastbarkeit). Erwartet window.QS_OPTIONS. */
(function () {
  "use strict";
  const OPT = window.QS_OPTIONS || {};

  function fmt(v, dez) {
    if (v === null || v === undefined || v === "") return "–";
    return Number(v).toLocaleString("de-CH", { minimumFractionDigits: dez, maximumFractionDigits: dez });
  }

  function form() { return document.getElementById("qs-form"); }

  let timer = null;
  function recalc() {
    clearTimeout(timer);
    timer = setTimeout(doCalc, 150);
  }

  function leiterToggle() {
    const va = form().querySelector('[name="verlegeart"]').value;
    const leiterSel = form().querySelector('[name="leiter"]');
    const nur3 = (OPT.verlegeart_nur_3l || []).includes(va);
    if (nur3) { leiterSel.value = "3"; leiterSel.disabled = true; }
    else { leiterSel.disabled = false; }
    // Verlegeart D -> Boden, Hinweis auf Temperatur-Label
    const tempLabel = document.getElementById("qs-temp-label");
    if (tempLabel) tempLabel.textContent = (va === "D") ? "Bodentemperatur [°C]" : "Umgebungstemperatur [°C]";
  }

  function doCalc() {
    const daten = {};
    form().querySelectorAll("input,select").forEach((i) => { daten[i.name] = i.value; });
    if (!daten.strom) { document.getElementById("qs-ergebnis").innerHTML = ""; return; }
    fetch("/rechner/querschnitt/api", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(daten),
    }).then((r) => r.json()).then((d) => { form()._letztesErgebnis = d; render(d); }).catch(() => {});
  }

  function render(d) {
    const ziel = document.getElementById("qs-ergebnis");
    if (!d) { ziel.innerHTML = ""; return; }
    if (d.fehler && d.fehler.length) {
      ziel.innerHTML = '<div class="alert alert-warning py-2">' + d.fehler.map((f) => "⚠ " + f).join("<br>") + "</div>";
      return;
    }
    const f = d.faktoren || {};
    const e = d.ergebnis;
    let html = "";

    if (e) {
      html += `<div class="alert alert-success py-3 mb-2">
        <div class="small text-muted">Kleinster zulässiger Querschnitt</div>
        <div class="display-6 fw-bold">${fmt(e.querschnitt, e.querschnitt < 10 ? 1 : 0)} mm²</div>
        <div>Belastbarkeit Iz = <strong>${fmt(e.iz, 1)} A</strong> ≥ In ${fmt(d.eingang.strom, 0)} A
          <span class="text-muted">(Tabellenwert ${fmt(e.i_tabelle, 1)} A)</span></div>
      </div>`;
    } else {
      html += '<div class="alert alert-danger py-2 mb-2"><strong>Kein passender Querschnitt gefunden.</strong></div>';
    }

    (f.warnungen || []).forEach((w) => {
      html += `<div class="alert alert-warning py-2 mb-2 small">⚠ ${w}</div>`;
    });

    html += `<div class="text-muted small mb-2">
      Korrekturfaktoren: Temperatur ${fmt(f.f_temp, 2)} · Häufung ${fmt(f.f_haeufung, 2)} · gesamt
      <strong>${fmt(f.f_total, 3)}</strong>${d.benoetigt_tabelle ? ` · benötigte Tabellen-Belastbarkeit ≥ ${fmt(d.benoetigt_tabelle, 1)} A` : ""}
    </div>`;

    // Übersichtstabelle
    if (d.uebersicht && d.uebersicht.length) {
      html += `<details class="mt-2"><summary class="small text-muted">Alle Querschnitte anzeigen</summary>
        <table class="table table-sm table-hover mt-2 mb-0" style="max-width:420px">
          <thead class="table-light"><tr><th>mm²</th><th class="text-end">Tabelle [A]</th><th class="text-end">Iz [A]</th><th></th></tr></thead><tbody>`;
      d.uebersicht.forEach((u) => {
        const gewaehlt = e && u.querschnitt === e.querschnitt;
        html += `<tr class="${gewaehlt ? "table-success fw-bold" : ""}">
          <td>${fmt(u.querschnitt, u.querschnitt < 10 ? 1 : 0)}</td>
          <td class="text-end">${u.i_tabelle == null ? "–" : fmt(u.i_tabelle, 1)}</td>
          <td class="text-end">${u.iz == null ? "–" : fmt(u.iz, 1)}</td>
          <td>${u.passt ? "✓" : ""}</td></tr>`;
      });
      html += "</tbody></table></details>";
    }
    ziel.innerHTML = html;
  }

  window.QSRechner = {
    init: function () {
      const fe = form();
      if (!fe) return;
      fe.querySelectorAll("input,select").forEach((i) => {
        i.addEventListener("input", recalc);
        i.addEventListener("change", () => { leiterToggle(); recalc(); });
      });
      leiterToggle();
    },
    // Baut die Ziel-URL fuer den IK-Rechner-Link, vorbelegt mit dem gewaehlten
    // Querschnitt + Material + Nennstrom dieser Berechnung.
    ikRechnerUrl: function (baseUrl) {
      const fe = form();
      const ergebnis = fe && fe._letztesErgebnis;
      const e = ergebnis && ergebnis.ergebnis;
      const params = new URLSearchParams();
      if (e) params.set("querschnitt", e.querschnitt);
      const material = fe.querySelector('[name="material"]');
      if (material && material.value) params.set("material", material.value);
      const strom = fe.querySelector('[name="strom"]');
      if (strom && strom.value) {
        params.set("nennstrom", strom.value);
        params.set("betriebsstrom", strom.value);
      }
      const qs = params.toString();
      return qs ? baseUrl + "?" + qs : baseUrl;
    },
  };
})();
