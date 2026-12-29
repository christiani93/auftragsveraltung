"""Verteilungswechsel — Rundgang-Tool beim Austausch einer Verteilung.

Workflow: einmal eine Mapping-Liste (alte -> neue Sicherungs-/Kreis-Bezeichnung)
anlegen, dann beim Gebäuderundgang je Steckdose/Gerät die alte Bezeichnung +
Beschreibung + gemessenes Ik Ende erfassen (Rundgang-Seite ist für Handy
optimiert). Am Ende zwei Auswertungen für den PC: die Legende (alle
Beschreibungen je neuer Bezeichnung, für Schema/Beschriftung) und das
Messprotokoll-Ik (kleinster Ik-Ende-Wert je neuer Bezeichnung).
"""
from __future__ import annotations

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from models.repos import (
    kunden,
    sichtbare_kunden,
    verteilungswechsel,
    vw_erfassung_hinzufuegen,
    vw_erfassung_loeschen,
    vw_legende,
    vw_mapping_hinzufuegen,
    vw_mapping_import,
    vw_mapping_loeschen,
    vw_neu_bezeichnung,
    vw_protokoll,
)

bp = Blueprint("verteilungswechsel", __name__)


def _f(wert):
    s = str(wert or "").strip().replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _session_or_404(session_id: str) -> dict:
    s = verteilungswechsel.get(session_id)
    if not s:
        abort(404)
    return s


@bp.route("/")
@login_required
def liste():
    sessions = sorted(verteilungswechsel.list(), key=lambda s: s.get("erstellt_am", ""), reverse=True)
    kunden_idx = {k["id"]: k for k in kunden.list()}
    for s in sessions:
        s["_kunde"] = kunden_idx.get(s.get("kunde_id"))
    return render_template("verteilungswechsel/liste.html", sessions=sessions)


@bp.route("/neu", methods=["GET", "POST"])
@login_required
def neu():
    if request.method == "POST":
        bezeichnung = request.form.get("bezeichnung", "").strip()
        if not bezeichnung:
            flash("Bezeichnung ist erforderlich.", "warning")
            return render_template("verteilungswechsel/neu.html", kunden=sichtbare_kunden(current_user))
        session = verteilungswechsel.create({
            "bezeichnung": bezeichnung,
            "kunde_id": request.form.get("kunde_id", "").strip() or None,
            "notizen": request.form.get("notizen", "").strip(),
            "mapping": [],
            "erfassungen": [],
        })
        flash(f"Verteilungswechsel „{bezeichnung}“ angelegt.", "success")
        return redirect(url_for("verteilungswechsel.detail", session_id=session["id"]))
    return render_template("verteilungswechsel/neu.html", kunden=sichtbare_kunden(current_user))


@bp.route("/<session_id>")
@login_required
def detail(session_id: str):
    session = _session_or_404(session_id)
    kunde = kunden.get(session["kunde_id"]) if session.get("kunde_id") else None
    return render_template("verteilungswechsel/detail.html", session=session, kunde=kunde)


@bp.route("/<session_id>/loeschen", methods=["POST"])
@login_required
def loeschen(session_id: str):
    _session_or_404(session_id)
    verteilungswechsel.delete(session_id)
    flash("Verteilungswechsel gelöscht.", "info")
    return redirect(url_for("verteilungswechsel.liste"))


# ----- Mapping (alt -> neu) ----------------------------------------------------

@bp.route("/<session_id>/mapping/hinzufuegen", methods=["POST"])
@login_required
def mapping_hinzufuegen(session_id: str):
    _session_or_404(session_id)
    alt = request.form.get("alt", "").strip()
    neu = request.form.get("neu", "").strip()
    if not alt or not neu:
        flash("Alte und neue Bezeichnung sind erforderlich.", "warning")
    else:
        vw_mapping_hinzufuegen(session_id, alt, neu)
        flash(f"{alt} → {neu} zum Mapping hinzugefügt.", "success")
    return redirect(url_for("verteilungswechsel.detail", session_id=session_id))


@bp.route("/<session_id>/mapping/import", methods=["POST"])
@login_required
def mapping_import(session_id: str):
    _session_or_404(session_id)
    anzahl = vw_mapping_import(session_id, request.form.get("text", ""))
    if anzahl:
        flash(f"{anzahl} Zuordnungen importiert.", "success")
    else:
        flash("Keine gültigen Zuordnungen erkannt. Format: alte Bezeichnung ; neue Bezeichnung (eine pro Zeile).", "warning")
    return redirect(url_for("verteilungswechsel.detail", session_id=session_id))


@bp.route("/<session_id>/mapping/<mapping_id>/loeschen", methods=["POST"])
@login_required
def mapping_loeschen(session_id: str, mapping_id: str):
    _session_or_404(session_id)
    vw_mapping_loeschen(session_id, mapping_id)
    return redirect(url_for("verteilungswechsel.detail", session_id=session_id))


# ----- Rundgang (Handy) ---------------------------------------------------------

@bp.route("/<session_id>/rundgang")
@login_required
def rundgang(session_id: str):
    session = _session_or_404(session_id)
    erfassungen = sorted(session.get("erfassungen") or [], key=lambda e: e.get("erfasst_am", ""), reverse=True)
    for e in erfassungen:
        e["neu"] = vw_neu_bezeichnung(session, e.get("alt"))
    return render_template("verteilungswechsel/rundgang.html", session=session, erfassungen=erfassungen)


@bp.route("/<session_id>/erfassen", methods=["POST"])
@login_required
def erfassen(session_id: str):
    _session_or_404(session_id)
    d = request.get_json(silent=True) or request.form
    alt = (d.get("alt") or "").strip()
    if not alt:
        return jsonify({"erfolg": False, "fehler": "Alte Bezeichnung ist erforderlich."}), 400
    eintrag = vw_erfassung_hinzufuegen(session_id, alt, d.get("beschreibung") or "", _f(d.get("ik_ende_a")))
    return jsonify({"erfolg": True, "eintrag": eintrag})


@bp.route("/<session_id>/erfassung/<erfassung_id>/loeschen", methods=["POST"])
@login_required
def erfassung_loeschen(session_id: str, erfassung_id: str):
    _session_or_404(session_id)
    vw_erfassung_loeschen(session_id, erfassung_id)
    return jsonify({"erfolg": True})


# ----- Auswertungen (PC) ---------------------------------------------------------

@bp.route("/<session_id>/legende")
@login_required
def legende(session_id: str):
    session = _session_or_404(session_id)
    return render_template("verteilungswechsel/legende.html", session=session, gruppen=vw_legende(session))


@bp.route("/<session_id>/protokoll")
@login_required
def protokoll(session_id: str):
    session = _session_or_404(session_id)
    return render_template("verteilungswechsel/protokoll.html", session=session, rows=vw_protokoll(session))
