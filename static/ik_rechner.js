/* IK-/Spannungsabfall-Rechner — gemeinsames Formular für Standalone-Seite und
   Messpunkt-Modal. Erwartet window.IK_OPTIONS (vom Server injiziert). */
(function () {
  "use strict";

  const OPT = window.IK_OPTIONS || {
    querschnitte: [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240],
    typen: { diazed: "DIAZED träge", nh: "NH gG/gL", lsb: "LS Char. B", lsc: "LS Char. C", lsd: "LS Char. D" },
    abschaltzeiten: [0.4, 5.0],
    nennstroeme_je_zeit: {},
    sf_default: 0.66,
  };

  // Laufende Nummer für eindeutige Datalist-IDs (das Formular kann mehrfach
  // existieren — Standalone-Seite + je Messpunkt-Modal).
  let instanzZaehler = 0;

  function el(html) {
    const t = document.createElement("template");
    t.innerHTML = html.trim();
    return t.content.firstElementChild;
  }

  function num(v) {
    if (v === null || v === undefined || v === "") return null;
    const n = parseFloat(String(v).replace(",", "."));
    return isNaN(n) ? null : n;
  }

  function fmt(v, dez) {
    if (v === null || v === undefined || v === "") return "–";
    return Number(v).toLocaleString("de-CH", {
      minimumFractionDigits: dez, maximumFractionDigits: dez,
    });
  }

  // Nennstrom-Liste für eine Abschaltzeit — numerischer Vergleich, da die
  // Server-Schlüssel ("0.4"/"5.0") und ein per JS gesetzter Wert (z.B. 5)
  // als String nicht exakt übereinstimmen müssen (String(5) === "5" !== "5.0").
  function nennstroemeFuerZeit(zeit) {
    const ziel = num(zeit);
    const map = OPT.nennstroeme_je_zeit || {};
    const key = Object.keys(map).find((k) => num(k) === ziel);
    return key ? map[key] : [];
  }

  // Diazed/NH-Kennfarbe + Baugrösse zum gewählten Schutzorgan-Typ + Nennstrom
  // (window.SICHERUNG_INFO, vom Server injiziert). Diazed ist nach Nennstrom
  // farbig gekennzeichnet; NH NICHT (dort codiert die Farbe Spannung/Klasse).
  function sicherungHinweis(typ, nennstrom) {
    const info = window.SICHERUNG_INFO || {};
    const n = num(nennstrom);
    if (!typ || n === null) return "";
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

  // ---- Formular aufbauen -----------------------------------------------------
  function buildForm() {
    const qOpts = OPT.querschnitte.map((q) => `<option value="${q}">${q} mm²</option>`).join("");
    const tOpts =
      '<option value="">— Schutzorgan —</option>' +
      Object.entries(OPT.typen).map(([k, l]) => `<option value="${k}">${l}</option>`).join("");
    const zOpts = OPT.abschaltzeiten
      .map((z) => `<option value="${z}">${z} s</option>`).join("");

    const form = el(`
      <div class="ik-rechner">
        <div class="row g-2">
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">IK am Anfang [A]</label>
            <input type="number" step="any" name="ik_anfang" class="form-control form-control-sm" placeholder="z.B. 850">
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">oder Rs Anfang [Ω]</label>
            <input type="number" step="any" name="rs_anfang" class="form-control form-control-sm" placeholder="z.B. 0.22">
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Länge [m]</label>
            <input type="number" step="any" name="laenge" class="form-control form-control-sm" placeholder="z.B. 25">
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Querschnitt</label>
            <input list="ik-qs" name="querschnitt" class="form-control form-control-sm" placeholder="mm²">
            <datalist id="ik-qs">${qOpts}</datalist>
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Material</label>
            <select name="material" class="form-select form-select-sm">
              <option value="cu">Kupfer</option>
              <option value="al">Aluminium</option>
            </select>
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Adern parallel</label>
            <input type="number" step="1" min="1" name="adern_parallel" class="form-control form-control-sm" placeholder="1" title="parallel verlegte Adern je Leiter — Querschnitt = Einzelader">
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Betriebsstrom [A]</label>
            <input type="number" step="any" name="betriebsstrom" class="form-control form-control-sm" placeholder="für Spg.-Abfall">
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Schutzorgan</label>
            <select name="typ" class="form-select form-select-sm">${tOpts}</select>
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0 ik-nennstrom-label">Nennstrom [A]</label>
            <div class="ik-nennstrom-wrap"><select name="nennstrom" class="form-select form-select-sm"><option value="">—</option></select></div>
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Abschaltzeit</label>
            <select name="abschaltzeit" class="form-select form-select-sm">${zOpts}</select>
          </div>
          <div class="col-6 col-md-3">
            <label class="form-label small mb-0">Sicherheitsfaktor</label>
            <input type="number" step="any" name="sicherheitsfaktor" class="form-control form-control-sm" value="${OPT.sf_default}">
          </div>
          <div class="col-6 col-md-3 ik-fi-wrap" style="display:none;">
            <label class="form-label small mb-0">FI Ansprechstrom I∆n [mA]</label>
            <input list="ik-fi-ma" name="fi_ma" class="form-control form-control-sm" placeholder="z.B. 30">
            <datalist id="ik-fi-ma"><option value="10"><option value="30"><option value="100"><option value="300"><option value="500"></datalist>
          </div>
          <div class="col-12">
            <div class="form-text ik-sicherung-info"></div>
          </div>
        </div>
        <div class="ik-ergebnis mt-3"></div>
        <div class="ik-laenge-rueck border-top mt-3 pt-3">
          <div class="fw-bold small mb-2">↩ Länge-Rückrechner
            <span class="text-muted fw-normal">— aus gemessenem Ik-Ende (nutzt IK-Anfang + Querschnitt + Material oben)</span>
          </div>
          <div class="row g-2 align-items-end">
            <div class="col-6 col-md-3">
              <label class="form-label small mb-0">Ik Ende gemessen [A]</label>
              <input type="number" step="any" name="ik_ende_mess" class="form-control form-control-sm" placeholder="z.B. 650">
            </div>
            <div class="col-6 col-md-3">
              <button type="button" class="btn btn-outline-secondary btn-sm w-100 ik-laenge-btn">Länge berechnen</button>
            </div>
            <div class="col-12 col-md-6">
              <div class="ik-laenge-ergebnis small text-muted"></div>
            </div>
          </div>
        </div>
      </div>
    `);

    const typSel = form.querySelector('[name="typ"]');
    const abschaltzeitSel = form.querySelector('[name="abschaltzeit"]');
    const sicherungInfoEl = form.querySelector(".ik-sicherung-info");
    const fiWrap = form.querySelector(".ik-fi-wrap");
    const nennWrap = form.querySelector(".ik-nennstrom-wrap");
    const nennLabel = form.querySelector(".ik-nennstrom-label");
    const nennListeId = "ik-ms-liste-" + (++instanzZaehler);
    function nennEl() { return form.querySelector('[name="nennstrom"]'); }

    // Sicherungen/LS: strikte Auswahl aus der Auslöse-Tabelle. Motorschutz: freie
    // Eingabe des MOTOR-Nennstroms (Datalist = Einstellwerte als Vorschlag),
    // gerechnet wird mit dem nächstgrösseren Einstellwert.
    function fuelleNennstrom(keep) {
      const prev = keep !== undefined ? keep : (nennEl() ? nennEl().value : "");
      if (typSel.value === "motorschutz") {
        const liste = OPT.nennstroeme_motorschutz || [];
        nennWrap.innerHTML =
          `<input type="number" step="any" min="0" name="nennstrom" list="${nennListeId}" class="form-control form-control-sm" placeholder="z.B. 18">` +
          `<datalist id="${nennListeId}">` + liste.map((a) => `<option value="${a}">`).join("") + "</datalist>";
        if (nennLabel) nennLabel.textContent = "Motor-Nennstrom [A]";
        if (prev) nennEl().value = prev;
      } else {
        const liste = nennstroemeFuerZeit(abschaltzeitSel.value);
        nennWrap.innerHTML =
          '<select name="nennstrom" class="form-select form-select-sm"><option value="">—</option>' +
          liste.map((a) => `<option value="${a}">${a} A</option>`).join("") + "</select>";
        if (nennLabel) nennLabel.textContent = "Nennstrom [A]";
        if (prev && liste.map(String).includes(String(prev))) nennEl().value = prev;
      }
    }
    function zeigeSicherungHinweis() {
      sicherungInfoEl.textContent = sicherungHinweis(typSel.value, nennEl() ? nennEl().value : "");
      fiWrap.style.display = typSel.value.indexOf("fils") === 0 ? "" : "none";
    }
    fuelleNennstrom();

    let timer = null;
    function recalc() {
      clearTimeout(timer);
      timer = setTimeout(doCalc, 150);
    }
    function doCalc() {
      const daten = {};
      form.querySelectorAll("input,select").forEach((i) => { daten[i.name] = i.value; });
      // nichts eingegeben -> Ergebnis leeren
      if (!daten.ik_anfang && !daten.rs_anfang && !daten.laenge && !daten.querschnitt) {
        form.querySelector(".ik-ergebnis").innerHTML = "";
        return;
      }
      fetch("/rechner/ik/api", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(daten),
      })
        .then((r) => r.json())
        .then((d) => { form._letztesErgebnis = d; renderErgebnis(form.querySelector(".ik-ergebnis"), d); })
        .catch(() => {});
    }

    // Event-Delegation: das Nennstrom-Feld wird je nach Typ neu aufgebaut
    // (Select ↔ freies Input bei Motorschutz), daher nicht pro Element binden.
    form.addEventListener("input", (ev) => {
      // Das Rückrechner-Feld speist NICHT die Vorwärtsberechnung.
      if (ev.target && ev.target.name === "ik_ende_mess") return;
      recalc();
    });
    form.addEventListener("change", (ev) => {
      const name = ev.target && ev.target.name;
      if (name === "ik_ende_mess") return;
      if (name === "abschaltzeit" || name === "typ") fuelleNennstrom();
      if (name === "typ" || name === "nennstrom") zeigeSicherungHinweis();
      recalc();
    });

    // ---- Länge-Rückrechner (aus gemessenem Ik-Ende) -------------------------
    const laengeBtn = form.querySelector(".ik-laenge-btn");
    const laengeErgEl = form.querySelector(".ik-laenge-ergebnis");
    const ikEndeMessInput = form.querySelector('[name="ik_ende_mess"]');
    function rueckrechnenLaenge() {
      const daten = {
        ik_ende: ikEndeMessInput.value,
        ik_anfang: form.querySelector('[name="ik_anfang"]').value,
        rs_anfang: form.querySelector('[name="rs_anfang"]').value,
        querschnitt: form.querySelector('[name="querschnitt"]').value,
        material: form.querySelector('[name="material"]').value,
        adern_parallel: form.querySelector('[name="adern_parallel"]').value,
      };
      fetch("/rechner/ik/laenge-api", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(daten),
      })
        .then((r) => r.json())
        .then((d) => {
          if (d.fehler && d.fehler.length) {
            laengeErgEl.className = "ik-laenge-ergebnis small text-danger";
            laengeErgEl.textContent = "⚠ " + d.fehler.join(" ");
            return;
          }
          if (d.laenge != null) {
            laengeErgEl.className = "ik-laenge-ergebnis small";
            laengeErgEl.innerHTML =
              "Länge ≈ <strong>" + fmt(d.laenge, 1) + " m</strong> " +
              '(R Schleife ' + fmt(d.r_schleife, 3) + " Ω) " +
              '<button type="button" class="btn btn-link btn-sm p-0 ms-1 ik-laenge-uebernehmen">→ in Länge-Feld übernehmen</button>';
            laengeErgEl.querySelector(".ik-laenge-uebernehmen").addEventListener("click", () => {
              const lf = form.querySelector('[name="laenge"]');
              lf.value = Math.round(d.laenge * 10) / 10;
              recalc();
            });
          }
        })
        .catch(() => {});
    }
    laengeBtn.addEventListener("click", rueckrechnenLaenge);
    ikEndeMessInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { e.preventDefault(); rueckrechnenLaenge(); }
    });

    form._fuelleNennstrom = fuelleNennstrom;
    form._recalc = recalc;
    form._zeigeSicherungHinweis = zeigeSicherungHinweis;
    zeigeSicherungHinweis();
    return form;
  }

  // ---- Ergebnis rendern ------------------------------------------------------
  function renderErgebnis(target, d) {
    if (!d) { target.innerHTML = ""; return; }
    if (d.fehler && d.fehler.length) {
      target.innerHTML =
        '<div class="alert alert-warning py-2 mb-2 small">' +
        d.fehler.map((f) => "⚠ " + f).join("<br>") + "</div>";
    } else {
      target.innerHTML = "";
    }

    let ampel = "";
    if (d.bestanden === true) {
      ampel = '<div class="alert alert-success py-2 mb-2"><strong>✔ Alles OK</strong> — das Schutzorgan schaltet in der geforderten Zeit ab.</div>';
    } else if (d.bestanden === false) {
      ampel = '<div class="alert alert-danger py-2 mb-2"><strong>✖ ACHTUNG — Abschaltbedingung nicht erfüllt!</strong> IK zu klein für dieses Schutzorgan.</div>';
    } else if (d.ik_ende != null) {
      ampel = '<div class="alert alert-secondary py-2 mb-2 small">Schutzorgan + Nennstrom wählen für die Abschalt-Bewertung.</div>';
    }

    const grid = `
      <div class="row g-2">
        <div class="col-6 col-lg-3">
          <div class="border rounded p-2 h-100">
            <div class="text-muted small">IK am Ende</div>
            <div class="fs-5 fw-bold">${fmt(d.ik_ende, 0)} A</div>
          </div>
        </div>
        <div class="col-6 col-lg-3">
          <div class="border rounded p-2 h-100">
            <div class="text-muted small">IK min (×${fmt(d.eingang.sicherheitsfaktor, 2)})</div>
            <div class="fs-5 fw-bold">${fmt(d.ik_min, 0)} A</div>
          </div>
        </div>
        <div class="col-6 col-lg-3">
          <div class="border rounded p-2 h-100">
            <div class="text-muted small">Erforderlich</div>
            <div class="fs-5 fw-bold">${fmt(d.erforderlich, 0)} ${d.erforderlich != null ? "A" : ""}</div>
            ${d.erforderlich_ik_ende != null ? `<div class="text-muted small">IK Ende ≥ ${fmt(d.erforderlich_ik_ende, 0)} A</div>` : ""}
            ${d.eingang.motorschutz_einstellwert ? `<div class="text-muted small">Einstellwert ${fmt(d.eingang.motorschutz_einstellwert, 2)} A (≥ Motor ${fmt(d.eingang.nennstrom, 1)} A)</div>` : ""}
          </div>
        </div>
        <div class="col-6 col-lg-3">
          <div class="border rounded p-2 h-100">
            <div class="text-muted small">Spannungsabfall</div>
            <div><span class="fw-bold">${fmt(d.uv_prozent_1ph, 2)} %</span> <span class="text-muted small">1-ph</span></div>
            <div><span class="fw-bold">${fmt(d.uv_prozent_3ph, 2)} %</span> <span class="text-muted small">3-ph</span></div>
          </div>
        </div>
      </div>
      <div class="text-muted small mt-2">
        Rs Anfang ${fmt(d.rs_anfang, 3)} Ω · R Schleife ${fmt(d.r_schleife, 3)} Ω · Rs total ${fmt(d.rs_total, 3)} Ω
        · UV ${fmt(d.uv_1ph, 2)} V (1-ph) / ${fmt(d.uv_3ph, 2)} V (3-ph)
      </div>`;

    target.innerHTML += ampel + grid;
  }

  // ---- Prefill / Werte lesen -------------------------------------------------
  function setVal(form, name, val) {
    const f = form.querySelector(`[name="${name}"]`);
    if (f && val !== undefined && val !== null && val !== "") f.value = val;
  }

  // Select-Option numerisch setzen — die Abschaltzeit-Options werden per JS
  // gerendert (${5.0} -> "5"), während Aufrufer "5.0" liefern können; ein direktes
  // sel.value = "5.0" würde keine Option treffen und das Feld leer lassen, was
  // wiederum die Nennstrom-Liste leert. Darum numerisch vergleichen.
  function setSelectNumeric(form, name, val) {
    const sel = form.querySelector(`[name="${name}"]`);
    const ziel = num(val);
    if (!sel || ziel === null) return;
    const treffer = Array.from(sel.options).find((o) => num(o.value) === ziel);
    if (treffer) sel.value = treffer.value;
  }

  function prefill(form, werte) {
    // Typ + Abschaltzeit zuerst, damit die Nennstrom-Liste passt (Motorschutz hat
    // eine eigene Liste, Sicherungen/LS eine je Abschaltzeit).
    if (werte.typ) setVal(form, "typ", werte.typ);
    if (werte.abschaltzeit) setSelectNumeric(form, "abschaltzeit", werte.abschaltzeit);
    form._fuelleNennstrom(werte.nennstrom);
    Object.keys(werte).forEach((k) => {
      if (k !== "abschaltzeit" && k !== "nennstrom" && k !== "typ") setVal(form, k, werte[k]);
    });
    if (werte.nennstrom) setVal(form, "nennstrom", werte.nennstrom);
    form._zeigeSicherungHinweis();
    form._recalc();
  }

  // ---- Öffentliche API -------------------------------------------------------
  window.IKRechner = {
    buildForm: buildForm,
    prefill: prefill,
    renderErgebnis: renderErgebnis,
    // Formular in Container einhängen (Standalone-Seite)
    mount: function (container) {
      const form = buildForm();
      container.appendChild(form);
      return form;
    },
  };
})();
