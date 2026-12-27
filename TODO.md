# Auftragsverwaltung — Offene Punkte

> Persistente ToDo-Liste fuer dieses Projekt. Wird beim Wechsel ins Projekt von
> Claude gelesen. Bei Aenderungen manuell aktuell halten.

Stand: 2026-12-27

## ERLEDIGT + DEPLOYED — Paket 1 Grundgerüst (2026-12-27 abends)

**Leitungsprüfungs-Modal + IK-Modal-Integration** (alles `templates/protocols/edit.html`):
- `#leitungModal` (✅-Button) zeigt 4 NIN-Ampelkarten via `/rechner/leitung/api`, Felder nach
  Gruppen (Kabel/Verlegung/Schutzorgan&Betrieb), **Auto-Berechnung** (jedes Feld `onchange`).
- IK-Modal (`#ikModal`, ⚡) um Leitungsprüfungs-Felder + Button „🔍 Leitungsprüfung" erweitert.
- 3 neue Messpunkt-Felder `verlegeart`/`isolierung`/`material` (repos.py, Gruppe „Leitung") —
  gespeichert, aber NICHT in MESSPUNKT_FELDER_UEBERSICHT (nicht im Kunden-PDF).
- Kabel-Autofill `[n]x[QS]mm²`; UV-Grenzwert default **4%**; Label belastete Leiter erklärt.
- Context-Processor `_inject_leitung_optionen()` → `window.LEITUNG_OPTIONS`.

## ERLEDIGT — Paket 1 Rest: IK-Modal Auto-Berechnung (2026-12-27 abends)

✅ **3. IK-Modal Auto-Berechnung** (Commit folgt): Leitungsprüfungs-Parameter im IK-Modal
   bauen sich jetzt dynamisch auf (`ikLeitungBautForm()`) und rechnen Auto-Berechnung
   bei `onchange` (wie im Leitungs-Modal). Container für Ampelkarten unten + Vorausfüllung
   aus der Zeile. UV=4%, bessere Leiter-Labels. `ikLeitungBerechnen()` + `ikLeitungRendererAmpelkarten()`.
   Beim Modal-Öffnen wird erste Berechnung gestartet.

## ERLEDIGT + DEPLOYED — Paket 1 Rest: Kabeltyp + Gesamtadern + IK-Modal-Merge (2026-12-27 spät)

1. ✅ **Kabeltyp mit ins Kabel-Format** (Commit `b85c2f9`) — Kabeltyp-Dropdown im
   Leitungs-Modal (✅) aus NIN Tab. 5 (`leitertypen_ortsfest_tabelle.py`, neues Feld `kurz`).
   Setzt die Isolierung automatisch (pvc/vpe) und stellt das Kurzzeichen voran → `TT 5x2.5mm²`.
   Context-Processor nutzt jetzt Tab. 5 (ortsfest) statt Tab. 6; UV-Default 4%.
2. ✅ **Kabel-Autofill Gesamtleiterzahl** (Commit `b85c2f9`) — getrenntes Dropdown „Adern
   gesamt" (fürs Label) neben „belastete Leiter" (für die Berechnung). Default folgt der
   belasteten Zahl (2→3, 3→5 Adern), manuell überschreibbar, beim Öffnen aus dem Kabel-String
   geparst. IK-Modal-Übernehmen leitet gesamt analog aus belasteten Leitern ab.
3b. ✅ **IK-Modal: Leitungsprüfung nutzt IK-Rechner-Parameter** (Commit `ad8fde8`) — keine
   Doppel-Eingabe mehr (Querschnitt/Länge/Material/Schutzorgan/Nennstrom/Abschaltzeit/
   Betriebsstrom/Adern parallel/IK-Anfang kommen aus dem IK-Rechner). Zusatz-Parameter per
   JS direkt ÜBER das IK-Ergebnis einsortiert, die 4 Ampelkarten direkt DARUNTER. IK-Feld-
   Änderungen lösen die Leitungsprüfung mit aus.

4. ✅ **Nachschlage-Assistenten im IK-Modal** (Commit `e5d91e5`) — die zwei Assistenten vom
   Standalone-Leitungs-Prüfer jetzt auch im IK-Modal: 🧭 Verlegeart-Assistent (Tab. 3, `VAHilfe`)
   schreibt ins Verlegeart-Feld, 🏷️ Bauartkurzzeichen/Isolierung (Tab. 5+6, `LeitertypHilfe`)
   übernimmt die Isolierung. Als aufklappbare `<details>`; neuer Context-Processor
   `_inject_hilfe_daten()` liefert VA_TAB3/VA_GRUPPEN/LEITERTYPEN/LEITERTYPEN_ORTSFEST.
5. ✅ **IK-Modal: Kabeltyp ins Kabel-Feld übernehmen** (Commit `71891e1`, SW v14) — Bug: der
   🏷️-Assistent setzte nur die Isolierung, der Kabeltyp landete nie in „Kabeltyp/Querschnitt",
   und „Werte übernehmen" füllte das Kabel-Feld nur wenn leer. Fix: `leitertyp_hilfe.js` hat jetzt
   optionalen `onPick(t)`-Callback; edit.html merkt sich `ikKabeltypKurz` und setzt das Kabel-Feld
   aktiv auf `[Typ] [Adern gesamt]x[QS]mm²` (z.B. `GKN 5x6mm²`, überschreibend).

### NOCH OFFEN aus Paket 1:
- Assistenten (Verlegeart/Leitungstyp) + Kabeltyp-Dropdown könnten auch ins ✅ Leitungs-Modal
  (#leitungModal) gespiegelt werden (dort bisher nur der Kabeltyp-Dropdown aus Commit b85c2f9).
  USER GEFRAGT (am Ende der Session), Entscheidung noch offen.
Details: Memory `project_paket_1_ik_modal`.

## ERLEDIGT — Auslösezeiten/I²t aus Herstellerdaten (Variante 2, 2026-12-27)

`kurzschlussfestigkeit.py` auf **Energievergleich I²t_durchlass ≤ (k·S)²** umgebaut:
- **Sicherungen (NH + Diazed gG):** echte SIBA/IEC-60269-Durchlasswerte (`_GG_I2T`,
  Ausschaltintegral 254/440 V, In 6–630 A) via `durchlass_i2t()`. Im strombegrenzenden
  Bereich (`ik_ende ≥ √(I²t/10 ms)`) Energievergleich mit Katalogwert, darunter
  konservative Zeitbetrachtung am Grenzstrom. gG-I²t hängt nur vom In ab → gilt für NH
  UND Diazed (genauer als Kurven-Ablesen); Diazed-Zwischenstufen → nächsthöhere Normstufe.
- **LS/Motorschutz:** magnetischer Bereich mit realistischen **~5 ms** (statt 0,1 s), plus
  Grenzfall-Hinweis im Band 5–10 ms (Hersteller lässt LS-I²t nur als Kurve).
- Frontend: Ampelkarte ④ zeigt je Methode A²s-Energievergleich bzw. ms/s-Zeit
  (`leitung_pruefung.js` + IK-/Leitungs-Modal in `edit.html`).
- Kernfall LS C13 @2 kA/1,5 mm²: besteht jetzt (7 ms ≥ 5 ms) statt falschem Durchfaller.

## ERLEDIGT + DEPLOYED — Paket 2+3 (2026-12-27 abends)

2. **Feld „Kabeltyp / Querschnitt" = `[Kabeltyp] [n]x[QS]mm²`:** Parsing-Funktionen
   `parse_kabelformat()` + `ableitung_aderzahl()` in models/repos.py deployed (Kabel bleibt String,
   on-the-fly geparst). *IK-Modal-Nutzung der Felder folgt mit Paket 1.*
3. **Messprotokoll-Umbau — Kontrolle-Feature:** `kontrolliert`/`kontrolliert_am` als MESSPUNKT_FELDER,
   `kontrolle_durchfuehren()` + Route `POST /<id>/kontrolle-durchfuehren` + Modal in detail.html.
   Messpunkte mit `datum ≤ Kontrolldatum` → kontrolliert. **Noch offen aus (a):** „ein Protokoll pro
   Verteilung" (new_protocol öffnet bestehendes) + „Zusammenführen"-Knopf — noch NICHT gebaut.
4. **Messpunkte-Übersicht (Kunden-PDF/HTML) Layout:** `MESSPUNKT_FELDER_UEBERSICHT` (11 statt 20+
   Spalten) + PDF Querformat via `{% block extra_head %}`. Memory `reference_pdf_templates`.

## Erledigt (2026-12-27 nachmittags)

- **Aufgaben-Seite „Fehlende Schemas/Legenden":** provisorische Verteiler ausblenden
  (Keyword-Filter `gifaskasten`/`steckdosen` auf Bezeichnung, `routes/installations.py`
  `dokumentation_offen`).
- **Messprotokoll-PDF:** A4 **Querformat** + Spaltenbreiten als **Prozent** (px lief rechts
  raus → abgeschnitten), 3 Spalten im PDF ausgeblendet (`ist_verteilung`/`laenge_m`/
  `betriebsstrom_a`, nur PDF). Browser-Druck: `.table-responsive` `overflow:visible`
  (Scrollbalken im Ausdruck weg). `templates/pdf/messprotokoll.html` + `_pdf_base.html` +
  `static/style.css` + `routes/pdf_export.py`.
- **Messprotokoll-Detail:** alle Aufträge mit dieser Verteilung anzeigen (nicht nur der
  erstellende) via `auftraege_fuer_anlagenteil`, erstellender markiert.

## Neu (2026-12-27): Elektro-Rechner (live auf Server)

IK-/Spannungsabfall-Rechner, Querschnitt-Rechner und Leitungs-Check ("Rückrechner")
sind gebaut + deployed (Modul `pruefung`, `models/ik_berechnung.py` +
`models/querschnitt_berechnung.py` + `models/leitung_pruefung.py`, `routes/rechner.py`,
`/rechner/ik` + `/rechner/querschnitt` + `/rechner/leitung`). Details siehe Memory
`project_ik_rechner` / `project_querschnitt_rechner` / `project_leitung_pruefer`.

Erledigt (2026-12-27):
- **Leitungs-Check / Rückrechner** (`/rechner/leitung`): konkrete Leitung gegen jetzt
  **4** NIN-Bedingungen (Belastbarkeit, Spg.-Abfall, Abschaltung, + **Kurzschlussfestigkeit
  Leiter** therm. NIN 4.3.1 Tab. 2 `t=(k·S/I)²`, Modul `models/kurzschlussfestigkeit.py`);
  rechnet nötigen IK-Anfang zurück. Memory `project_leitung_pruefer`.
- **Tab. 3 Verlegeart-Assistent** (`/rechner/verlegeart` + Assistent in Querschnitt-
  Rechner & Leitungs-Check): komplette NIN 5.2.3 Tab. 3 (KZ 1–80) als Lookup, inkl.
  Hohlraum-Fälle (V/De) und E/F-Mehrdeutigkeit. `models/verlegeart_tabelle.py`,
  `static/verlegeart_hilfe.js`. Memory `project_verlegeart_assistent`.
- **Messprotokoll ↔ Rechner integriert** (Commits bis `ebc5f03`): neue Messpunkt-Felder
  `laenge_m`, `betriebsstrom_a`, `ist_verteilung`; je Zeile ⚡(IK-Rechner) + ✅(Leitung
  prüfen) mit Query-Param-Prefill (`/rechner/ik` + `/rechner/leitung`). **IK-Anfang von der
  Verteilung** (`gemessen_ik_a` via `ik_anfang_fuer_teil`), NICHT vom Ik-Ende der Zeile.
  Verteilungs-Zeilen setzen Abschaltzeit 5s; Aufbau-Sync übernimmt Ik-Ende→`gemessen_ik_a`.
  Bugfix: Nennstrom-Dropdown für 5s war leer (String "5" vs. "5.0", jetzt numerisch).
- **Diazed/NH + Leitertypen-Nachschlage** (`models/sicherungstypen_tabelle.py`,
  `leitertypen_tabelle.py`): Diazed Kennfarbe-nach-Strom + Baugrössen; NH Farbe-nach-
  Spannung(!); Tab. 6 ortsveränderliche Leiter. Live-Hinweis in IK-Rechner/Leitungs-Prüfer/
  Messprotokoll-Modal. Querschnitt-Rechner „IK-Rechner"-Link übernimmt Werte. Memory
  `reference_sicherungstypen_tabellen`.
- **Motoren-Richtwerte + Einspeisung (Netztrafo)** (`/rechner/motoren`, `/rechner/einspeisung`):
  Tab. 13.18/30.18 + Tab. 29.14 als Lookup/Rechner. Memory `project_motoren_einspeisung`.
- **Trafo als Wurzel am Anlagenteil** (Commit `89d172e`): Anlagenteil-Wurzel kann den Ik
  aus einem Verteiltrafo (+ opt. Speisekabel) beziehen statt gemessen (Felder `trafo_kva`
  etc.; `trafo_ik_a`/`wurzel_ik_a` in repos; gemessen hat Vorrang; fliesst als IKmax in
  `ik_anfang_fuer_teil`; Aufbau zeigt „aus Trafo"). Plus **Panel „Rechner & Nachschlagewerke"**
  auf der Anlagenteil-Edit-Seite, vorbefüllt mit Ik-Anfang/Betriebsstrom/Querschnitt des Teils.
- **Parallele Trafos** (Commit `c4ffe9a`): `trafo_anzahl` (z.B. Deligno 2× 630 kVA) →
  Z_T/m, Ik an der Sammelschiene ×m; im Einspeisungs-Rechner + am Anlagenteil.
- **Gemessener ↔ gerechneter Ik je Aufbau-Knoten** (Commit `0ad369f`): `_ikmax` rechnet
  den Ik durch die Hierarchie (Wurzel=Trafo, sonst Upstream reduziert um eigene Zuleitung,
  Felder `leitung_laenge_m`/`leitung_material`). Effektiv = gemessen vor gerechnet
  (Fallback beidseitig); Aufbau zeigt Quelle + Abweichung Δ. Memory `project_motoren_einspeisung`.
- **Nennstrom + eigene Trafo-Nenndaten** (Commit `4860d63`): Einspeisung zeigt I_N;
  optional S_N/u_K/P_Cu/U-sek (Typenschild) für genaue Z_T/R_T/X_T statt Tabelle
  (`trafo_kva_eigen`/`trafo_uk_prozent`/`trafo_pcu_w`/`trafo_u_sekundaer`). Reproduziert
  die Tabelle exakt. Plus Zuleitungs-Feld `leitung_adern_parallel` am Anlagenteil.
- **Parallele Adern in den Rechnern** (Commit `6a04567`): Feld „Adern parallel" in
  IK-Rechner + Leitung-prüfen (`adern_parallel`): Einzelader-Querschnitt eintragen,
  R/Schleife ÷ n, Belastbarkeit × n, Thermik mit Gesamtquerschnitt. Anlagenteil-Prefill
  reicht `leitung_adern_parallel`/`leitung_material` an die Rechner-Links durch. SW v12.
  Memory `project_ik_rechner`.
- **Aufgaben-Seite „Fehlende Schemas / Legenden"** (Commit `b2ea176`): Route
  `installations.dokumentation_offen` (`/anlagen/dokumentation-offen`), Link im Kunden-Nav.
  Listet Verteilungen ohne `schema`/`legende` in `teil["anhang"]`. Memory `project_auftragsverwaltung`.
- **Tab. 5 ortsfest verlegte Leiter — Isolierungs-Nachschlag** (SW v13):
  `models/leitertypen_ortsfest_tabelle.py` (22 Zeilen: PVC-Aderleitung/Installations-/
  Energiekabel, FE0…, H07Z, PV-Kabel) parallel zu Tab. 6. Betriebstemp → Isolierung
  (70 °C=PVC, 90 °C=VPE, 120 °C=None). Nachschlage-Assistent (`leitertyp_hilfe.js`) zeigt
  jetzt BEIDE Tabellen als Optgroups in Querschnitt-Rechner + Leitung-prüfen.
  Bauartkurzzeichen aus fotografierter Tabelle — bei Zweifel gegen NIN prüfen.
- **Motorschutzschalter: freie Motor-Nennstrom-Eingabe** (SW v13): Bei Typ „Motorschutz"
  wird das Nennstrom-Feld zur freien Eingabe (statt fixem Dropdown); gerechnet wird mit
  dem **nächstgrösseren Einstellwert** (`motorschutz_einstellwert` in `ik_berechnung.py`,
  Kleinster ≥ Motor-In). Einstellwert wird im Ergebnis angezeigt. IK-Rechner + Leitung-
  prüfen + Messpunkt-Modal. Motor-In > 25 A → kein Motorschutzschalter (None).

Offen:
- **Querschnitt-Rechner (Dimensionieren) — parallele Leiter**: bewusst NOCH NICHT gebaut
  (NIN hat Sonderregeln für parallele Leiter beim Dimensionieren). IK-Rechner + Leitung-
  prüfen können parallele Adern bereits; User angeboten, offen ob auch im Querschnitt-Rechner.
- **Tab. 15 (VPE/Al, E/F/G) — Spalte "Verlegeart E, 2 belastete Leiter"**:
  Teilweise erledigt (2026-12-27). Scharfer Screenshot bestätigt: die Quelle (NIN-PDF)
  druckt diese Spalte AB 50 mm² selbst fehlerhaft (2L < 3L, physikalisch unmöglich;
  300 mm² = "5433"-Glitch). Kleine Querschnitte 1,5–35 mm² sind sauber und jetzt in
  `_T15` eingetragen. ≥50 mm² bleibt bewusst `None` (kein autoritativer Wert
  verifizierbar, nur ±3 % Rekonstruktion → zu riskant für Sicherheits-Dimensionierung).
  Zum Schliessen: echte NIN-Buchwerte Spalte 1 ≥50 mm² ablesen → `_T15` ergänzen.
- Querschnitt-Rechner v2 (nur falls gewünscht): mineralisolierte Kabel (Tab. 8/9),
  Erdreich-Häufung (Tab. 22/23), Erdreich-Wärmeleitfähigkeit (Tab. 20).
- IK-Rechner: Rückrechnen (Länge/Parameter aus gemessenem Wert) — war als
  "Zukunftsmusik" markiert.

## Neu (2026-09-02): Lagermaterial-Modul

**Zweck:** Firmen-Lagerverwaltung wird selbst übernommen, weil der Lieferant
seit ~1 Jahr die Bestell-/Lagerlisten nicht mehr liefert. Ziel = eigene
Barcode-Lagerlisten erstellen und ausdrucken. UNABHÄNGIG vom auftragsbezogenen
`material` (Rapport/Lieferscheine).

- Neues Modul `lager` (opt-in, wie Verleih; Admin sieht es automatisch).
  Blueprint `routes/lager.py`, Templates `templates/lager/`, Store
  `lagerartikel.json`, Helfer in `models/repos.py`.
- Funktionen: Scannen (USB-Handscanner Keyboard-Wedge + optional Kamera via
  html5-qrcode), Artikel-Stammdaten mit Lagerort/Lieferant (Autocomplete),
  Bestand +/- Schnellaktion, Nachbestell-Flag + Mindestbestand-Schwelle.
- Datenmodell Lagerartikel: `barcode` (gescannter EAN der Verpackung, Scan-
  Schlüssel), `lieferant` (Würth / Elektro-Material AG, Autocomplete inkl.
  Standard-Lieferanten), `bestellnummer` (E-Nr bzw. Würth-Artikel-Nr = womit
  real bestellt wird), `lagerort`, `bestand`, `mindestbestand`, `bestellmenge`,
  `nachbestellen`, `einheit`, `notizen`.
- Erfassung: Chris scannt alle Artikel selbst am Regal (EAN) und ergänzt
  Lieferant + Bestellnummer + Lagerort.
- Zwei Druckansichten mit clientseitig gerenderten Barcodes (JsBarcode CODE128,
  keine Server-Dependency). **Gedruckter Barcode = gescannter EAN** (damit die
  eigene Liste wieder abscannbar ist → Artikel im eigenen System finden);
  Lieferant + Bestellnummer stehen als **Text** daneben für die reale Bestellung:
  - **Lagerliste (Katalog)** `/lager/lagerliste` — ALLE Artikel nach Lagerort,
    je Barcode + „Bestellen"-Spalte zum Aushängen. Ersatz für Lieferanten-Liste.
  - **Bestellliste** `/lager/bestellliste` — nur markierte/knappe Artikel,
    nach Lieferant, konkrete Einzelbestellung.
- Lookup (`/lager/nach-barcode`) matcht EAN UND Bestellnummer, leerzeichen-tolerant.
- Bestellliste zeigt Spalten Bestand / Mindestbestand / Bestellmenge getrennt.
- EAN-Produktsuche (`models/produktsuche.py`, Route `/lager/produktdaten`):
  Best-Effort-Lookup öffentlicher DBs (UPCitemdb Trial ohne Key; optional
  OpenGTINDB via Env `OPENGTINDB_QUERYID`) → schlägt Bezeichnung im Formular vor
  (Button + Auto-Versuch beim Anlegen). Fachhandelsartikel (Würth/EM) meist NICHT
  in öffentlichen DBs → kein Treffer ist normal, Fallback manuelle Erfassung.
  Env-Schalter `PRODUKTSUCHE_AKTIV=0` deaktiviert. Alle Netzfehler geschluckt.
- Noch offen/Ideen: CSV-Import für Erstbestückung, Bestell-Historie,
  Dashboard-Kachel „X nachzubestellen".

## Lagermaterial — Verbrauch & Bestell-Workflow (2026-11-05, deployt)

Grosse Erweiterung in dieser Session (Commits bis `c61af5e`):
- **Lieferschein-Import = Wareneingang**: PDF (Würth + EM) einlesen → Verbrauchs-
  Historie (`lagerlieferscheine.json`) UND Bestand buchen (fehlende Artikel werden
  angelegt, Lagerort zuweisbar falls leer). Würth-Parser neu in
  `models/lieferschein.py`.
- **Verbrauchs-Übersicht** `/lager/verbrauch`: Ø-Monatsverbrauch (Einkauf≈Verbrauch),
  voraussichtlicher Bestand (rechnerisch, nicht destruktiv; `bestand_stand`-Stichtag),
  „reicht noch X Tage", **Bestellvorschlag** (erst ab 2 Lieferungen), **Bestands-
  kontrolle**-Gruppe (unsicher + letzte Lieferung ≥14 Tage). EAN + Ist-Bestand
  inline editierbar, Kamera-Scan (html5-qrcode).
- Status-Felder: `kein_ean`, `ausgelaufen`, `bestellt`/`bestellt_am`. „Artikel ohne
  EAN"-Liste `/lager/ohne-ean`. „Bestellt/unterwegs" verhindert Mehrfachbestellung,
  wird beim Wareneingang auto-aufgehoben.

## Lagermaterial — Bestellvorschlag EAN-Gruppierung + Lieferzeit (2026-11-05)

- **Bestellvorschlag in zwei Gruppen**: „mit EAN (scannbar)" mit gerendertem
  CODE128-Barcode (JsBarcode) zum Scannen mit der Würth-App, und „ohne EAN
  (manuell)" mit Artikelnummer als Text (im Shop über Notebook eintippen).
- **Abhaken**: Checkbox je Zeile (+ Kopf-Checkbox „alle"), Buttons „Markierte als
  bestellt" (→ unterwegs) und „Markierte auf Bestellliste". `bestellen_markieren`
  liest die Menge jetzt per `menge_<id>` (robust gegen abgewählte Zeilen).
- **Lieferzeit pro Artikel gemessen**: beim Wareneingang / „✓ erhalten" wird
  `Lieferdatum − bestellt_am` berechnet und als `lieferzeit_historie` (+ gleitender
  Schnitt `lieferzeit_tage`) am Artikel gespeichert (`lieferzeit_update` in repos,
  0–90 Tage plausibel, letzte 10 Messungen). `_projektion` nutzt den gemessenen
  Artikel-Wert; wo keiner existiert, greift der globale Standard (Query-Param
  `lieferzeit`, Default **2** Tage = obere Grenze von „1–2 Tage je nach Bestellzeit").
  Bestellschwelle = Rhythmus + Lieferzeit (früher bestellen); Menge deckt den
  Verbrauch während der Lieferzeit mit. Anzeige je Zeile (⏱ X Tg. ✓/Std.).
- **EAN nachtragen im Vorschlag**: „ohne EAN"-Gruppe hat wieder EAN-Scan (Handscanner
  + Kamera) und „∅ kein EAN"-Button; „kein EAN" auch in der Bestandskontrolle ergänzt.
- **Artikel-Detail**: Verbrauchsübersicht 1/3/6/12 Monate (kumulativ, aus
  Lieferscheinen) + gemessene Lieferzeit (`lagerartikel_verbrauch_perioden`).
- **Reihenfolge** der Karten: Bestellvorschlag → Bestandskontrolle → Unterwegs.
- **Verbrauch = Nachbestell-Modell** (`_verbrauch_kennzahlen`): Ø-Verbrauch =
  (Gesamtmenge − Menge der **1. Lieferung**) ÷ Spanne (erste..letzte Lieferung).
  Die 1. Lieferung ist Grundbestand (z.B. nie erfasster Restbestand vor August) und
  zählt NICHT als Verbrauch; die gerade gelieferte letzte Menge bläht den Schnitt
  nicht mehr auf. Braucht automatisch ≥2 Lieferungen. `lagerlieferschein_verbrauch`
  liefert dafür `erste_menge`. Wirkt überall (Bestellvorschlag, Übersicht, Statistik).
- **Liefereinheit (LE) / LE-Zählung**: Feld `liefereinheit` (LE = Stück pro
  Bestelleinheit) pro Artikel, **manuell** gepflegt (NICHT das letzte Token der
  Würth-Artikelnummer-Zeile – das ist NICHT die Packungs-/Bestellgröße!). Ist-Bestand
  in LE zählbar (Edit-Formular JS + Bestandskontrolle `pakete`→×LE via `bestand_aendern`).
  Bestellvorschlag zeigt die Menge als **x × LE** (auf ganze LE aufgerundet, auch für
  die Bestellliste); fehlt die LE, wird sie im Vorschlag inline abgefragt
  (`liefereinheit_setzen`). Verbrauchsrate bleibt stückbasiert → LE verfälscht sie nicht.
- **Statistik** `/lager/statistik` (`lager_top_verbrauch_pro_lagerort`): Top-Verbrauch
  (Ø/Monat) je Lagerort, Zeitfenster + Top-N wählbar, Balken je Artikel. Lagerort je
  Gruppe direkt umbenennen/zusammenführen (`lagerort_umbenennen`, setzt alle Artikel
  des Orts um) mit Vorschlagsliste bestehender Orte. Hinweis: Ø/Monat kann bei kurzer
  Historie stark überhöht wirken (gleiche Schätzlogik wie Verbrauchs-Übersicht, „?"=unsicher).

**Offen / Ideen (optional, auf User-Wunsch):**
- „überfällig"-Marker für `bestellt`-Artikel ab X Tagen unterwegs.
- Dashboard-Kachel „X nachzubestellen" / Bestell-Historie (aus altem TODO).
- **User-Aufgabe (kein Code):** einmalige physische Inventur der aktiv genutzten
  Artikel — Lieferscheine erst ab Anfang August eingelesen, Restbestand davor nicht
  erfasst → gespeicherter/voraussichtlicher Bestand tendenziell zu tief, bis gezählt.
  Bohrer D3,5mm (`Spiralbohrer…D3,5MM`, Art `0625250350 961`) hat noch keinen EAN.

## Erledigt 2026-11-18 (diese Session)

- **Messprotokoll-Tabelle schmaler**: feste Spaltenbreiten via `<colgroup>` (statt
  content-getriebenem Auto-Layout) + Zeilenumbruch statt Überlauf, erste Spalte
  (Datum) sticky beim horizontalen Scrollen. Blätter `templates/protocols/detail.html`
  + `messpunkte_kunde.html`, CSS `.protokoll-tabelle` in `static/style.css`.
- **Öffentlicher QR-Link pro Verteilung**: Anlagenteil (Typ „Verteilung") bekommt
  optional `public_token` (`secrets.token_urlsafe(16)`). Öffentliche, loginfreie Seite
  `/v/<token>` (neues Blueprint `routes/public.py`, in `app.py` via
  `endpoint.startswith("public.")` aus `require_login()` ausgenommen) zeigt NUR
  Schema/Legende/Foto dieser Verteilung. QR-Code/Label zum Ausdrucken
  (`installations.qr_label` + `/teil/<id>/qr.png`). **Neue Dependency `qrcode`**
  (pure-Python, nutzt Pillow — HostPoint-OK) in `requirements.txt`.
- **Sammel-QR-Druck pro Kunde**: `/anlagen/kunde/<id>/qr-labels` rendert alle
  Verteilungen eines Kunden als 3-Spalten-Raster auf einem Blatt (fehlende Tokens
  werden dabei auto-erzeugt) → Papier sparen. Button auf der Kunden-Detailseite.
- **Würth-Angebot 143718414 abgeglichen** (Analyse, kein Code): Excel-Liste auf
  Chris' Desktop `Wuerth-Angebot-143718414_Lagerabgleich.xlsx` (Übersicht + Angebot
  463 Pos. farbcodiert + „Nur im Lager" 147). Abgleich-Quirk siehe
  Memory `project_lagermaterial` (VE-Code-Suffix in gespeicherter `bestellnummer`).
  Zahlen: 94 aktiv im Lager · 2 ausgelaufen · 367 neu · 26 Würth-Auslauf (Preis 0.00,
  davon 24 Aderendhülsen-Altserie + 2 Gestell-Boxen). Kundennr **361057240** (ETAVIS).
- **Zusammenfassungs-XLSX + Generator-Skript** auf Chris' Desktop erstellt:
  `Lager-Abgleich-Zusammenfassung.xlsx` (Blatt 1 Status-Übersicht, Blatt 2
  Bezeichnungs-Beispiele) + `Lager-Abgleich-Zusammenfassung.py` (openpyxl, via
  PowerShell-Python laufen lassen — Bash-Tool findet kein Python, siehe Memory
  `reference_dev_env`).

**Erledigt (Würth-Lagerabgleich):** ALLE 463 Angebots-Positionen in Klartext
ausgeschrieben (Kategorie + Typ + Grösse) → neue Datei auf Chris' Desktop
`Wuerth-Angebot-143718414_Lagerabgleich_Klartext.xlsx` (non-destruktiv, Original
bleibt; Würth-Kurzcode zur Referenz in neuer Spalte „Würth-Kurzbez. (Original)").
Blatt „Angebot (463 Pos.)" Spalte B = Klartext. Blatt „Nur im Lager (147)"
ebenfalls auf Klartext umgeschrieben (129 Positionen; 18 reine Bohrer-Kurznamen
wie „Bohrer 7.5mm" bewusst belassen laut Memory), Würth-Rohtext in Spalte
„Würth-Original (Lang)". Jetzt sind beide Blätter vollständig lesbar.
- **Druck-Katalog** `Lager-Katalog-Druck.html` auf Chris' Desktop: eine Druckseite
  pro Lagerort (22 Seiten, 243 Lager-Positionen = 96 „Im Lager" aus Angebot + 147
  Lager-only), Tabelle Bezeichnung/Bestellnummer/Soll/leere „Gezählt"-Spalte für
  die Nachzählung. A4 hoch, Seitenumbruch je Lagerort. Im Browser öffnen → Strg+P.
- **Druck-Katalog MIT EAN** `Lager-Katalog-EAN-Druck.html` auf Chris' Desktop:
  Variante OHNE Bestandsfelder, dafür scannbarer **Strichcode (Code128)** + EAN-
  Nummer je Position. Quelle = Live-Lager-DB `lagerartikel.json` (Feld `barcode`,
  249 Artikel, 248 mit EAN) vom Server (`ssh hostpoint`) geholt; Namen per
  Bestellnummer mit Klartext verknüpft (246/249; 3 Fixanker hart gemappt).
  Barcodes via pip `python-barcode` (nur lokal) als inline-SVG → kein Internet
  beim Drucken nötig. Eine Seite pro Lagerort (22).
- **Bug gefixt:** openpyxl verschluckte beim 2. Speichern die „Bestand"-Spalte im
  Angebot-Blatt der Klartext-Datei → per Artikelnummer aus Original wiederhergestellt.
  Merke: nach openpyxl-Save mit `data_only=True` gegenprüfen, dass keine Spalte fehlt.
  Lagerort-Tippfehler in Chris' Daten (eigene Kategorien): „Beschirftung",
  „Hackenschraube" — nicht von mir, bei Gelegenheit in der App korrigieren.
Hinweis: Das ältere `Lager-Abgleich-Zusammenfassung.xlsx` hat weiterhin nur das
5-Beispiel-Blatt — bei Bedarf dort auf die neue Klartext-Liste verweisen.

**Offen (nach Katalog-Session 2026-12-02):**
- Klartext-Namen stehen bisher nur in den Excel-/HTML-Dateien, NICHT in der App-DB
  (`lagerartikel.json`). User gefragt, ob wir die sauberen Namen zurück in die App
  übernehmen sollen — noch keine Entscheidung.
- Zwei Druck-Kataloge auf dem Desktop (`Lager-Katalog-Druck.html` mit Soll/Gezählt
  für Inventur, `Lager-Katalog-EAN-Druck.html` mit Barcodes). User soll entscheiden,
  ob beide bleiben.
- Falls ein Strichcode am Regal nicht sauber einliest: `module_width` im Generator
  erhöhen (aktuell 0.26 mm, Code128).
- Lagerort-Tippfehler „Beschirftung"/„Hackenschraube" in der App korrigieren.

## Erledigt 2026-12 (PDF-Export + Bestellimport)

- **PDF-Export sichtbar gemacht** (Commit `2378a35`): Die WeasyPrint-PDF-Routen
  für Auftragsliste + Messpunkte pro Kunde waren vorhanden, aber nirgends
  verlinkt. Jetzt „📄 PDF herunterladen"-Button auf `auftraege/kunde_liste.html`
  und `protocols/messpunkte_kunde.html` (Browser-Druck bleibt als Zweitoption).
  `pdf.auftraege_pro_kunde` koppelt den Offen/Alle-Filter (`?alle=1`).
- **Lager-Katalog als echtes PDF** (Commit `aed5c72`): `pdf.lager_katalog` +
  `templates/pdf/lager_katalog.html`, eine Seite pro Lagerort, serverseitig
  erzeugte Code128-Barcodes als SVG-data-URI via neuem `models/barcodes.py`
  (`code128_datauri`). **Neue Dependency `python-barcode`** (pure-Python, jetzt
  auf dem Server — NICHT mehr nur lokal). Button auf `lager/lagerliste.html`.
  Verifiziert: 34 Seiten, 22 Lagerorte, 250/250 Artikel mit Barcode.
  WeasyPrint läuft voll auf HostPoint (verifiziert, rendert echte PDFs).
- **Bestellung importieren** (Commit `3480558`): Gegenstück zum Lieferschein-
  Import. Würth-Shop-Bestellung („Format Bestellbestätigung") als **openTRANS
  (XML)** oder **ASCII V4** hochladen → gefundene Lagerartikel als
  „bestellt/unterwegs" markieren (`bestellt_am` = Bestelldatum). Beim späteren
  Lieferschein-Wareneingang wird `bestellt` auto aufgehoben + echte Lieferzeit
  gemessen. Parser `models/bestellung.py`, Routen `lager.bestellung_import` /
  `lager.bestellung_uebernehmen`, Vorschau `lager/bestellung_import.html`,
  Upload-Block auf `/lager/lieferscheine`. Match-Regel (empirisch, 4/4): VE =
  letztes Feld/Token, Artikelnummer = Rest; Lager-`bestellnummer` ohne VE.

**Offen / Ideen aus dieser Session (optional, auf User-Wunsch):**
- **Bestellliste als PDF** (Zwilling zum Lager-Katalog): `/lager/bestellliste`
  ist noch reiner Browser-Druck; mit demselben `code128_datauri`-Helfer schnell
  als Server-PDF baubar. Angeboten, noch offen.
- **Bestellimport — neue Artikel anlegen:** nicht gefundene Positionen werden
  derzeit nur angezeigt + übersprungen (bewusst, da ohne Bestand/Lagerort). Auf
  Wunsch um „neuen Artikel direkt anlegen" erweiterbar.
- Weitere Lieferanten-/Format-Parser bei Bedarf (Datanorm, UGL, weitere Händler).

## Erledigt (zur Erinnerung, kann bei Bedarf geloescht werden)

- Crashguard-Rollout: `.env` auf dem Server gesetzt, Deploy-Skript nutzt das
  Playbook-Restart-Pattern (`supervisorctl -c ~/.services/supervisord/hostpoint.conf`).
- Stempelung-System, Auftrag-Status "Abgerechnet" (Archiv), Bilder-Verkleinerung,
  Zeitbuchung-Mitarbeiter-Dropdown — alle laut Code-Gegenpruefung vorhanden.
- Teams (Projektleiter/Monteur-Zuordnung fuer Auftraege + Kunden, Checkboxen,
  Mehrfachauswahl), Zeiterfassung-Wochenuebersicht, Rapport-Uebersicht mit
  Teil-/Komplettabrechnung (personenbezogen fuer Zeit, tagesbezogen), Material-
  verwaltung mit Lieferschein-Import (Elektro-Material AG), Auftrag-Detailseite
  in Zeit/Material-Unterseiten aufgeteilt.

## Architektur-Notiz

- **Eigenstaendig** — NICHT vom AdminPortal verwaltet, bewusst eigene Grund-URL `auftrage.xahizivi.myhostpoint.ch` (NICHT im z-b.tech-Cluster)
- Port 8815
- Deploy folgt dem Playbook-Pattern aus `hostpoint-flask-deploy.md` (eigene `supervisord.conf`)
- Flutter-Builds vorhanden (`build-flutter-*.bat`) → mobile Hybrid-Strategie (separates Thema, nicht Teil dieser TODO)
