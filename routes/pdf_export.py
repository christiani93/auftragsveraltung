"""PDF-Export via WeasyPrint. Rendert Jinja-Templates direkt nach PDF."""
from __future__ import annotations

from datetime import date
from io import BytesIO

from flask import Blueprint, abort, render_template, request, send_file

from models.barcodes import code128_datauri
from models.repos import (
    MESSPUNKT_FELDER,
    MESSPUNKT_FELDER_UEBERSICHT,
    anlagen,
    anlagen_fuer_kunde,
    auftraege,
    auftraege_fuer_kunde,
    kunden,
    lagerartikel_sortiert,
    messgeraete,
    messprotokolle,
    messpunkte_gruppiert_fuer_kunde,
    verteilungswechsel,
    vw_legende,
    vw_protokoll,
    zeitbuchungen_fuer_auftrag,
    zeitsumme_h,
)

bp = Blueprint("pdf", __name__)


def _render_pdf(html: str, filename: str):
    """Rendert HTML via WeasyPrint zu PDF und liefert als Download."""
    from weasyprint import HTML
    buf = BytesIO()
    HTML(string=html, base_url=".").write_pdf(buf)
    buf.seek(0)
    return send_file(
        buf, mimetype="application/pdf",
        as_attachment=True, download_name=filename,
    )


@bp.route("/auftraege/kunde/<kunde_id>")
def auftraege_pro_kunde(kunde_id: str):
    """Alle Aufträge eines Kunden als PDF, mit Zeitbuchungen."""
    kunde = kunden.get(kunde_id)
    if not kunde:
        abort(404)
    # Gleicher Filter wie die Browser-Ansicht (auftraege.kunde_liste): standard-
    # maessig nur aktive Auftraege, mit ?alle=1 alle inkl. erledigt/abgerechnet.
    aktive_status = ("offen", "in_arbeit")
    alle_anzeigen = request.args.get("alle") == "1"
    kunde_auftraege = sorted(
        auftraege_fuer_kunde(kunde_id),
        key=lambda a: a.get("erteilungsdatum", ""),
        reverse=True,
    )
    if not alle_anzeigen:
        kunde_auftraege = [a for a in kunde_auftraege if a.get("status") in aktive_status]
    rows = []
    for a in kunde_auftraege:
        eintraege = zeitbuchungen_fuer_auftrag(a["id"])
        rows.append({
            "auftrag": a,
            "zeitbuchungen": eintraege,
            "zeitsumme": zeitsumme_h(eintraege),
            "anzahl_teile": len(a.get("anlagenteil_ids") or []),
        })

    html = render_template(
        "pdf/auftraege_kunde.html",
        kunde=kunde,
        rows=rows,
        erstellt_am=date.today().isoformat(),
        gesamtstunden=sum(r["zeitsumme"] for r in rows),
    )
    safe_name = kunde["name"].replace(" ", "_").replace("/", "_")
    return _render_pdf(html, f"Auftragsliste_{safe_name}_{date.today().isoformat()}.pdf")


@bp.route("/messpunkte/kunde/<kunde_id>")
def messpunkte_pro_kunde(kunde_id: str):
    """Alle Messpunkte eines Kunden als PDF, gruppiert nach Anlagenteil.

    Protokolle werden auf der Verteilung/dem Verteilstromkreis erfasst — daher
    bildet das jeweilige Anlagenteil die Gruppe; Messpunkte mehrerer Protokolle
    auf demselben Teil werden zusammengefasst und nach Datum sortiert.
    """
    kunde = kunden.get(kunde_id)
    if not kunde:
        abort(404)
    gruppen_list, gesamt = messpunkte_gruppiert_fuer_kunde(kunde_id)

    html = render_template(
        "pdf/messpunkte_kunde.html",
        kunde=kunde, gruppen=gruppen_list, gesamt=gesamt,
        messpunkt_felder=MESSPUNKT_FELDER_UEBERSICHT,
        erstellt_am=date.today().isoformat(),
    )
    safe_name = kunde["name"].replace(" ", "_").replace("/", "_")
    return _render_pdf(html, f"Messpunkte_{safe_name}_{date.today().isoformat()}.pdf")


@bp.route("/messprotokoll/<protokoll_id>")
def messprotokoll_einzeln(protokoll_id: str):
    """Ein einzelnes Messprotokoll als PDF (SiNa-Vorbereitung)."""
    p = messprotokolle.get(protokoll_id)
    if not p:
        abort(404)
    anlage = anlagen.get(p.get("anlage_id"))
    kunde = kunden.get(anlage["kunde_id"]) if anlage else None
    # Multi- + Single-Field-Kompatibilitaet
    ids = p.get("messgeraet_ids") or []
    if not ids and p.get("messgeraet_id"):
        ids = [p["messgeraet_id"]]
    geraete = [messgeraete.get(gid) for gid in ids]
    geraete = [g for g in geraete if g]
    auftrag = auftraege.get(p.get("auftrag_id")) if p.get("auftrag_id") else None

    # Felder, die im PDF nicht gebraucht werden (bleiben in der Browser-Ansicht
    # und im Editor erhalten) — spart Platz in der breiten Messpunkt-Tabelle.
    pdf_ausgeblendet = {"ist_verteilung", "laenge_m", "betriebsstrom_a"}
    pdf_felder = [f for f in MESSPUNKT_FELDER if f["name"] not in pdf_ausgeblendet]

    html = render_template(
        "pdf/messprotokoll.html",
        protokoll=p, anlage=anlage, kunde=kunde, geraete=geraete, auftrag=auftrag,
        messpunkt_felder=pdf_felder,
        erstellt_am=date.today().isoformat(),
    )
    return _render_pdf(html, f"Messprotokoll_{protokoll_id}_{p.get('datum', '')}.pdf")


@bp.route("/lager/katalog")
def lager_katalog():
    """Kompletter Lager-Katalog als PDF, nach Lagerort gruppiert, jeder Artikel mit
    serverseitig gerendertem Code128-Barcode (= gescannter EAN, Fallback Bestell-Nr)
    zum Abscannen beim Bestellen. Ersatz fuer die frueher vom Lieferanten gelieferte
    Lagerliste -- echtes PDF statt Browser-Druck."""
    artikel = lagerartikel_sortiert()
    gruppen: list[tuple[str, list]] = []
    idx: dict[str, int] = {}
    for a in artikel:
        ort = (a.get("lagerort") or "").strip() or "Ohne Lagerort"
        if ort not in idx:
            idx[ort] = len(gruppen)
            gruppen.append((ort, []))
        code = a.get("barcode") or a.get("bestellnummer")
        gruppen[idx[ort]][1].append((a, code128_datauri(code)))

    html = render_template(
        "pdf/lager_katalog.html",
        gruppen=gruppen, anzahl=len(artikel),
        erstellt_am=date.today().isoformat(),
    )
    return _render_pdf(html, f"Lager-Katalog_{date.today().isoformat()}.pdf")


@bp.route("/verteilungswechsel/<session_id>/legende")
def vw_legende_pdf(session_id: str):
    session = verteilungswechsel.get(session_id)
    if not session:
        abort(404)
    kunde = kunden.get(session["kunde_id"]) if session.get("kunde_id") else None
    html = render_template(
        "pdf/vw_legende.html",
        session=session, kunde=kunde, gruppen=vw_legende(session),
        erstellt_am=date.today().isoformat(),
    )
    safe_name = session["bezeichnung"].replace(" ", "_").replace("/", "_")
    return _render_pdf(html, f"Legende_{safe_name}_{date.today().isoformat()}.pdf")


@bp.route("/verteilungswechsel/<session_id>/protokoll")
def vw_protokoll_pdf(session_id: str):
    session = verteilungswechsel.get(session_id)
    if not session:
        abort(404)
    kunde = kunden.get(session["kunde_id"]) if session.get("kunde_id") else None
    html = render_template(
        "pdf/vw_protokoll.html",
        session=session, kunde=kunde, rows=vw_protokoll(session),
        erstellt_am=date.today().isoformat(),
    )
    safe_name = session["bezeichnung"].replace(" ", "_").replace("/", "_")
    return _render_pdf(html, f"Ik-Werte_{safe_name}_{date.today().isoformat()}.pdf")
