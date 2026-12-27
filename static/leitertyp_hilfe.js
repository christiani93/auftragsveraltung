/* Leitertyp-Nachschlage-Assistent (NIN 5.2.1 Tab. 6 — ortsveränderliche Leiter
   aus Litzen). Zeigt zu einem gewählten Leitungstyp das Bauartkurzzeichen (SEV
   vor Cenelec) + max. Betriebstemperatur und kann daraus (wenn eindeutig) die
   Isolierstoff-Klasse (PVC/VPE) im Rechner übernehmen. Erwartet window.LEITERTYPEN. */
(function () {
  "use strict";
  const TYPEN = window.LEITERTYPEN || [];
  const ISOLIERUNG_LABEL = { pvc: "PVC (70 °C)", vpe: "VPE/EPR (90 °C)" };

  function typSelect() {
    const sel = document.createElement("select");
    sel.className = "form-select form-select-sm";
    sel.innerHTML = '<option value="">— Leitungstyp wählen (Tab. 6) —</option>' +
      TYPEN.map((t, i) => {
        const kennzeichen = t.sev || t.cenelec || "";
        return `<option value="${i}">${kennzeichen ? kennzeichen + " — " : ""}${t.name}</option>`;
      }).join("");
    return sel;
  }

  // Hängt den Assistenten in `container` ein; `isolierungSelect` wird optional
  // gesetzt, wenn die Max.-Betriebstemperatur eindeutig PVC oder VPE zuordnet.
  function attach(opts) {
    const container = opts.container;
    const isolierungSelect = opts.isolierungSelect;
    if (!container) return;

    const sel = typSelect();
    const info = document.createElement("div");
    info.className = "mt-1 small";
    container.appendChild(sel);
    container.appendChild(info);

    sel.addEventListener("change", () => {
      info.innerHTML = "";
      if (sel.value === "") return;
      const t = TYPEN[Number(sel.value)];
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
