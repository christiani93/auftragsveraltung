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

  // Numerischer Vergleich statt String-Gleichheit: Server-Schlüssel sind
  // "0.4"/"5.0", ein gesetzter Wert kann aber z.B. als "5" ankommen.
  function nennstroemeFuerZeit(zeit) {
    const ziel = Number(zeit);
    const map = OPT.nennstroeme_je_zeit || {};
    const key = Object.keys(map).find((k) => Number(k) === ziel);
    return key ? map[key] : [];
  }

  // Nennstrom-Feld aufbauen. Sicherungen/LS: strikte Auswahl aus der Tabelle.
  // Motorschutz: freie Eingabe des MOTOR-Nennstroms (Datalist = Einstellwerte als
  // Vorschlag), gerechnet wird mit dem nächstgrösseren Einstellwert.
  function fuelleNennstrom() {
    const typ = form().querySelector('[name="typ"]').value;
    const zeit = form().querySelector('[name="abschaltzeit"]').value;
    const wrap = document.getElementById("lt-nennstrom-wrap");
    const label = document.getElementById("lt-nennstrom-label");
    const prevEl = form().querySelector('[name="nennstrom"]');
    const prev = prevEl ? prevEl.value : "";
    if (typ === "motorschutz") {
      const liste = OPT.nennstroeme_motorschutz || [];
      wrap.innerHTML =
        '<input type="number" step="any" min="0" name="nennstrom" list="lt-ms-liste" class="form-control form-control-sm" placeholder="z.B. 18">' +
        '<datalist id="lt-ms-liste">' + liste.map((a) => `<option value="${a}">`).join("") + "</datalist>" +
        '<div class="form-text">Motor-Nennstrom → gerechnet mit nächstgrösserem Einstellwert.</div>';
      if (label) label.textContent = "Motor-Nennstrom In [A]";
    } else {
      const liste = nennstroemeFuerZeit(zeit);
      wrap.innerHTML = '<select name="nennstrom" class="form-select form-select-sm"><option value="">—</option>' +
        liste.map((a) => `<option value="${a}">${a} A</option>`).join("") + "</select>";
      if (label) label.textContent = "Nennstrom In [A]";
    }
    const neu = form().querySelector('[name="nennstrom"]');
    if (prev && neu) {
      if (neu.tagName === "SELECT") {
        if (Array.from(neu.options).some((o) => String(o.value) === String(prev))) neu.value = prev;
      } else {
        neu.value = prev;
      }
    }
  }

  // Diazed/NH-Kennfarbe + Baugrösse zum gewählten Schutzorgan-Typ + Nennstrom
  // (window.SICHERUNG_INFO, vom Server injiziert). Diazed ist nach Nennstrom
  // farbig gekennzeichnet; NH NICHT (dort codiert die Farbe Spannung/Klasse).
  function sicherungHinweis(typ, nennstrom) {
    const info = window.SICHERUNG_INFO || {};
    const n = Number(nennstrom);
    if (!typ || nennstrom === "" || isNaN(n)) return "";
    if (typ === "diazed") {
      const farbe = (info.diazed_farben || {})[String(Math.round(n))];
      const g = (info.diazed_groessen || []).find((x) => n >= x.von && n <= x.bis);
      const teile = [];
      if (farbe) teile.push("Farbe " + farbe);
      if (g) teile.push("Grösse " + g.groesse + " (" + g.gewinde + ")");
      return teile.length ? "🔧 " + teile.join(" · ") : "";
    }
    if (typ === "nh") {
      const g = (info.nh_groessen || []).find((x) => n >= x.von && n <= x.bis);
      return "🔧 " + (g ? "Grösse ca. " + g.groesse : "Grösse unbekannt") +
        " · Farbe nach Spannung/Betriebsklasse (nicht nach Strom), gG 500 V meist weiss/neutral";
    }
    return "";
  }

  function zeigeSicherungHinweis() {
    const el = document.getElementById("lt-sicherung-info");
    if (!el) return;
    const typ = form().querySelector('[name="typ"]').value;
    const nennstrom = form().querySelector('[name="nennstrom"]').value;
    el.textContent = sicherungHinweis(typ, nennstrom);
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
    const b = d.belastbarkeit, s = d.spannungsabfall, a = d.abschaltung, k = d.kurzschlussfestigkeit, e = d.eingang;

    let gesamt;
    if (d.gesamt === true) gesamt = '<div class="alert alert-success py-2 mb-3"><strong>✔ Leitung erfüllt alle prüfbaren Bedingungen.</strong></div>';
    else if (d.gesamt === false) gesamt = '<div class="alert alert-danger py-2 mb-3"><strong>✖ Leitung NICHT zulässig</strong> — mindestens eine Bedingung verletzt.</div>';
    else gesamt = '<div class="alert alert-secondary py-2 mb-3"><strong>Teilweise bewertet</strong> — für die Abschaltbedingung fehlt der IK am Anfang (siehe unten).</div>';

    // 1) Belastbarkeit
    let c1 = `<div class="col-12 col-lg-3"><div class="border rounded ${cardCls(b.bestanden)} p-2 h-100">
      <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">① Überlastschutz</span>${badge(b.bestanden)}</div>
      <div class="mt-1">Iz = <strong>${fmt(b.iz, 1)} A</strong> ${b.In != null ? (b.iz != null && b.iz >= b.In ? "≥" : "&lt;") : ""} In ${fmt(b.In, 0)} A</div>
      <div class="text-muted small">Tabelle ${fmt(b.i_tabelle, 1)} A · f<sub>T</sub> ${fmt(b.f_temp, 2)} · f<sub>H</sub> ${fmt(b.f_haeufung, 2)} · f ${fmt(b.f_total, 3)}${b.adern_parallel > 1 ? " · × " + b.adern_parallel + " parallel" : ""}</div>
      ${(b.warnungen || []).map((w) => `<div class="text-warning small mt-1">⚠ ${w}</div>`).join("")}
    </div></div>`;

    // 2) Spannungsabfall
    let c2 = `<div class="col-12 col-lg-3"><div class="border rounded ${cardCls(s.bestanden)} p-2 h-100">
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
    const msNote = a.motorschutz_einstellwert
      ? `<div class="text-muted small mt-1">Motorschutz-Einstellwert ${fmt(a.motorschutz_einstellwert, 2)} A (≥ Motor ${fmt(e.nennstrom, 1)} A) → magn. Auslösung ${fmt(a.erforderlich, 0)} A</div>`
      : "";
    let c3 = `<div class="col-12 col-lg-3"><div class="border rounded ${cardCls(a.startwert_bekannt ? a.bestanden : null)} p-2 h-100">
      <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">③ Abschaltbedingung</span>${badge(a.startwert_bekannt ? a.bestanden : null)}</div>
      ${a_inner}${msNote}
    </div></div>`;

    // 4) Kurzschlussfestigkeit Leiter (thermisch, 4.3.1 Tab. 2)
    let c4 = "";
    if (k) {
      const a2s = (v) => fmt(v, 0) + " A²s";
      // Prüfmethode je Geräteklasse + passende Haupt-/Detailzeile
      let hauptZeile, methText;
      if (k.methode === "sicherung_energie") {
        // Energievergleich mit katalogisiertem Durchlasswert (strombegrenzend)
        hauptZeile = `Leiter ${a2s(k.e_leiter)} ${k.bestanden ? "≥" : "&lt;"} Durchlass-I²t ${a2s(k.e_durchlass)}`;
        methText = `(k·S)² gegen Ausschalt-I²t (gG, strombegrenzend) bei Ik ${fmt(k.i_pruef, 0)} A`;
      } else if (k.methode === "sicherung_zeit") {
        hauptZeile = `Leiter hält <strong>${fmt(k.t_zulaessig, 2)} s</strong> ${k.bestanden ? "≥" : "&lt;"} Abschaltzeit ${fmt(k.t_pruef, 2)} s`;
        methText = `am Auslöse-Grenzstrom ${fmt(k.i_pruef, 0)} A (Abschmelzbereich, Worst Case)`;
      } else if (k.methode === "ls_magnetisch") {
        hauptZeile = `Leiter hält <strong>${fmt(k.t_zulaessig * 1000, 1)} ms</strong> ${k.bestanden ? "≥" : "&lt;"} Auslösezeit ${fmt(k.t_pruef * 1000, 0)} ms`;
        methText = `magnetische Momentauslösung bei Ik ${fmt(k.i_pruef, 0)} A`;
      } else {
        hauptZeile = `Leiter hält <strong>${fmt(k.t_zulaessig, 2)} s</strong> ${k.bestanden ? "≥" : "&lt;"} Auslösezeit ${fmt(k.t_pruef, 2)} s`;
        methText = `thermische Auslösung bei Ik ${fmt(k.i_pruef, 0)} A`;
      }
      c4 = `<div class="col-12 col-lg-3"><div class="border rounded ${cardCls(k.bestanden)} p-2 h-100">
        <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">④ Kurzschlussfestigkeit Leiter</span>${badge(k.bestanden)}</div>
        <div class="mt-1">${hauptZeile}</div>
        <div class="text-muted small">k = ${fmt(k.k, 0)} (4.3.1 Tab. 2) · ${methText}${k.ik_quelle === "mindest_ik_ende" ? " · Mindest-Ik (Abschaltbed.)" : ""}</div>
        ${k.warnung ? `<div class="text-warning small mt-1">⚠ ${k.warnung}</div>` : ""}
      </div></div>`;
    } else {
      c4 = `<div class="col-12 col-lg-3"><div class="border rounded border-secondary p-2 h-100">
        <div class="d-flex justify-content-between align-items-center"><span class="fw-semibold small">④ Kurzschlussfestigkeit Leiter</span>${badge(null)}</div>
        <div class="text-muted small mt-1">Nicht bewertbar (IK oder k-Faktor fehlt).</div>
      </div></div>`;
    }

    ziel.innerHTML = gesamt + '<div class="row g-2">' + c1 + c2 + c3 + c4 + "</div>" +
      `<div class="text-muted small mt-2">Leitung: ${fmt(e.querschnitt, e.querschnitt < 10 ? 1 : 0)} mm² ${e.material_label} · ${fmt(e.laenge, 0)} m · ${e.verlegeart_label}</div>`;
  }

  window.LTRechner = {
    init: function () {
      const fe = form();
      if (!fe) return;
      fuelleNennstrom();
      // Event-Delegation: das Nennstrom-Feld wird je nach Typ neu aufgebaut
      // (Select ↔ freies Input bei Motorschutz), daher nicht pro Element binden.
      fe.addEventListener("input", recalc);
      fe.addEventListener("change", (ev) => {
        const name = ev.target && ev.target.name;
        if (name === "abschaltzeit" || name === "typ") fuelleNennstrom();
        if (name === "typ" || name === "nennstrom") zeigeSicherungHinweis();
        toggles(); recalc();
      });
      toggles();
      zeigeSicherungHinweis();
    },
    // Formular aus einer Werte-Map (z.B. aus Query-Params) vorbelegen — z.B. aus
    // einer Messprotokoll-Zeile heraus aufgerufen. Nennstrom-Optionen hängen von
    // der Abschaltzeit ab, daher erst diese setzen, dann die Liste neu füllen.
    prefill: function (daten) {
      const fe = form();
      if (!fe || !daten) return;
      // Typ + Abschaltzeit zuerst, damit die Nennstrom-Liste passt.
      const typEl = fe.querySelector('[name="typ"]');
      if (typEl && daten.typ) typEl.value = daten.typ;
      const zeit = fe.querySelector('[name="abschaltzeit"]');
      if (zeit && daten.abschaltzeit) zeit.value = daten.abschaltzeit;
      fuelleNennstrom();
      Object.keys(daten).forEach((name) => {
        const el = fe.querySelector(`[name="${name}"]`);
        if (el && daten[name] !== undefined && daten[name] !== null) el.value = daten[name];
      });
      toggles();
      zeigeSicherungHinweis();
      recalc();
    },
  };
})();
