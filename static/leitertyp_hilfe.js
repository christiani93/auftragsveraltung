/* Leitertyp-Nachschlage-Assistent (NIN 5.2.1):
   - Tab. 5 — ortsfest verlegte Leiter (fest verlegte Installations-/Energiekabel,
     Aderleitungen) -> window.LEITERTYPEN_ORTSFEST
   - Tab. 6 — ortsveränderliche Leiter aus Litzen (Schnüre/Schlauchleitungen)
     -> window.LEITERTYPEN
   Zeigt zu einem gewählten Leitungstyp das Bauartkurzzeichen (CH/SEV · Cenelec)
   + Nennspannung + max. Betriebstemperatur und kann daraus (wenn eindeutig) die
   Isolierstoff-Klasse (PVC/VPE) im Rechner übernehmen. */
(function () {
  "use strict";
  const ISOLIERUNG_LABEL = { pvc: "PVC (70 °C)", vpe: "VPE/EPR (90 °C)" };

  // Kombinierte Liste beider Tabellen; `_gruppe` steuert die Optgroup-Zuordnung.
  const ALLE = []
    .concat((window.LEITERTYPEN_ORTSFEST || []).map((t) => ({ ...t, _gruppe: "ortsfest" })))
    .concat((window.LEITERTYPEN || []).map((t) => ({ ...t, _gruppe: "ortsver" })));

  function optionHtml(t, i) {
    const kennzeichen = t.sev || t.cenelec || "";
    return `<option value="${i}">${kennzeichen ? kennzeichen + " — " : ""}${t.name}</option>`;
  }

  function typSelect() {
    const sel = document.createElement("select");
    sel.className = "form-select form-select-sm";
    const ortsfest = ALLE.map((t, i) => [t, i]).filter(([t]) => t._gruppe === "ortsfest");
    const ortsver = ALLE.map((t, i) => [t, i]).filter(([t]) => t._gruppe === "ortsver");
    let html = '<option value="">— Leitungstyp wählen —</option>';
    if (ortsfest.length) {
      html += '<optgroup label="Tab. 5 — ortsfest verlegt (fest installiert)">' +
        ortsfest.map(([t, i]) => optionHtml(t, i)).join("") + "</optgroup>";
    }
    if (ortsver.length) {
      html += '<optgroup label="Tab. 6 — ortsveränderlich (Schnüre/Schlauchleitungen)">' +
        ortsver.map(([t, i]) => optionHtml(t, i)).join("") + "</optgroup>";
    }
    sel.innerHTML = html;
    return sel;
  }

  // Hängt den Assistenten in `container` ein; `isolierungSelect` wird optional
  // gesetzt, wenn die Max.-Betriebstemperatur eindeutig PVC oder VPE zuordnet.
  function attach(opts) {
    const container = opts.container;
    const isolierungSelect = opts.isolierungSelect;
    // Optionaler Callback: erhält den gewählten Tab-5/6-Eintrag (bzw. null beim
    // Zurücksetzen) — z.B. um das Kurzzeichen ins Kabel-Feld zu übernehmen.
    const onPick = opts.onPick || function () {};
    if (!container) return;

    const sel = typSelect();
    const info = document.createElement("div");
    info.className = "mt-1 small";
    container.appendChild(sel);
    container.appendChild(info);

    sel.addEventListener("change", () => {
      info.innerHTML = "";
      if (sel.value === "") { onPick(null); return; }
      const t = ALLE[Number(sel.value)];
      onPick(t);
      const kennzeichen = [t.sev, t.cenelec].filter(Boolean).join(" · Cenelec ");
      let html = `<div><strong>Bauartkurzzeichen:</strong> ${kennzeichen || "–"}</div>`;
      html += `<div><strong>Nennspannung U₀/U:</strong> ${t.u || "–"} V · <strong>Max. Temp. im Betrieb:</strong> ${t.max_temp_betrieb} °C</div>`;
      if (t.isolierung && isolierungSelect) {
        html += `<button type="button" class="btn btn-sm btn-outline-primary mt-1" id="leitertyp-uebernehmen">
          Isolierung „${ISOLIERUNG_LABEL[t.isolierung]}" übernehmen</button>`;
      } else if (!t.isolierung) {
        html += '<div class="text-muted mt-1">Keine eindeutige Zuordnung zu PVC/VPE — Belastbarkeit direkt in der NIN prüfen.</div>';
      }
      info.innerHTML = html;
      const btn = info.querySelector("#leitertyp-uebernehmen");
      if (btn) {
        btn.addEventListener("click", () => {
          isolierungSelect.value = t.isolierung;
          isolierungSelect.dispatchEvent(new Event("change", { bubbles: true }));
          isolierungSelect.dispatchEvent(new Event("input", { bubbles: true }));
        });
      }
    });

    return { typSelect: sel };
  }

  window.LeitertypHilfe = { attach: attach };
})();
