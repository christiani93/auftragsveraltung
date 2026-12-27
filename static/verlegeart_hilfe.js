/* Verlegeart-Assistent (NIN 5.2.3 Tab. 3). Baut ein Situations-Dropdown, das aus der
   Installationssituation die Referenz-Verlegeart bestimmt und ein Ziel-<select
   name="verlegeart"> setzt. Erwartet window.VA_TAB3 (Liste) + window.VA_GRUPPEN (map). */
(function () {
  "use strict";
  const TAB3 = window.VA_TAB3 || [];
  const GRUPPEN = window.VA_GRUPPEN || {};
  const BY_KZ = {};
  TAB3.forEach((s) => { BY_KZ[String(s.kz)] = s; });

  // Tab-3-"art" -> Schlüssel im Verlegeart-Dropdown der Rechner.
  function artToKey(art) {
    if (art === "G") return "G_h"; // G = Einzelleiter frei; Default horizontal
    return art;
  }

  function hohlraumArt(schwellen, vde) {
    const r = parseFloat(String(vde).replace(",", "."));
    if (isNaN(r)) return null;
    for (const [vmin, vmax, art] of schwellen) {
      if (r >= vmin && (vmax === null || r < vmax)) return art;
    }
    return null;
  }

  function situationsSelect() {
    const sel = document.createElement("select");
    sel.className = "form-select form-select-sm";
    sel.innerHTML = '<option value="">— Situation wählen (Tab. 3) —</option>';
    Object.keys(GRUPPEN).forEach((gkey) => {
      const og = document.createElement("optgroup");
      og.label = GRUPPEN[gkey];
      TAB3.filter((s) => s.gruppe === gkey).forEach((s) => {
        const o = document.createElement("option");
        o.value = String(s.kz);
        const t = s.text.length > 85 ? s.text.slice(0, 83) + "…" : s.text;
        o.textContent = "KZ " + s.kz + " — " + t;
        og.appendChild(o);
      });
      if (og.children.length) sel.appendChild(og);
    });
    return sel;
  }

  // Hängt den Assistenten in `container` ein und steuert `verlegeartSelect`.
  function attach(opts) {
    const container = opts.container;
    const vaSel = opts.verlegeartSelect;
    const onChange = opts.onChange || function () {};
    if (!container || !vaSel) return;

    const sit = situationsSelect();
    const extra = document.createElement("div");
    extra.className = "mt-1";
    const hinweis = document.createElement("div");
    hinweis.className = "form-text small";
    container.appendChild(sit);
    container.appendChild(extra);
    container.appendChild(hinweis);

    function setVerlegeart(key) {
      if (!key) return;
      const ok = Array.from(vaSel.options).some((o) => o.value === key);
      if (ok) { vaSel.value = key; vaSel.dispatchEvent(new Event("change", { bubbles: true })); onChange(); }
    }

    function render() {
      extra.innerHTML = "";
      hinweis.textContent = "";
      const s = BY_KZ[sit.value];
      if (!s) return;
      hinweis.textContent = s.hinweis || "";

      if (s.art === null) {
        hinweis.textContent = (s.hinweis ? s.hinweis + " " : "") + "In der Norm in Bearbeitung — keine Referenz-Verlegeart.";
        return;
      }
      if (s.art === "E_F") {
        // Auswahl mehradrig (E) / einadrig (F)
        const efSel = document.createElement("select");
        efSel.className = "form-select form-select-sm";
        efSel.innerHTML = '<option value="E">E — mehradriges Kabel</option><option value="F">F — einadrige Kabel</option>';
        efSel.addEventListener("change", () => setVerlegeart(efSel.value));
        extra.appendChild(efSel);
        hinweis.textContent = (s.hinweis ? s.hinweis + " " : "") + "E für mehradrige Kabel, F für einadrige Kabel.";
        setVerlegeart("E");
        return;
      }
      if (s.art === "hohlraum") {
        const bed = s.schwellen.map(([a, b, art]) =>
          b === null ? ("V ≥ " + a + "×De → " + art) : (a + "×De ≤ V < " + b + "×De → " + art)
        ).join("; ");
        const wrap = document.createElement("div");
        wrap.className = "input-group input-group-sm";
        wrap.style.maxWidth = "260px";
        wrap.innerHTML = '<span class="input-group-text">V / De</span>' +
          '<input type="number" step="any" class="form-control" placeholder="Verhältnis">';
        const inp = wrap.querySelector("input");
        const out = document.createElement("span");
        out.className = "input-group-text";
        out.textContent = "?";
        wrap.appendChild(out);
        inp.addEventListener("input", () => {
          const art = hohlraumArt(s.schwellen, inp.value);
          out.textContent = art || "?";
          if (art) setVerlegeart(art);
        });
        extra.appendChild(wrap);
        hinweis.textContent = "V = Hohlraumtiefe, De = Aussendurchmesser. " + bed + ".";
        return;
      }
      // Eindeutige Verlegeart
      const key = artToKey(s.art);
      setVerlegeart(key);
      let h = s.hinweis || "";
      if (s.art === "G") h = (h ? h + " " : "") + "Verlegeart G (Einzelleiter frei): horizontal (G_h) / vertikal (G_v) ggf. anpassen.";
      hinweis.textContent = h ? h + " " : "";
      hinweis.textContent += "→ Verlegeart " + s.art + " gesetzt.";
    }

    sit.addEventListener("change", render);
    return { situationsSelect: sit };
  }

  window.VAHilfe = { attach: attach, situationsSelect: situationsSelect };
})();
