"""Rechner — Kurzschlussstrom (IK) und Spannungsabfall.

Standalone-Seite zum schnellen Durchrechnen plus JSON-API, die auch das
Messpunkt-Modal im Messprotokoll nutzt.
"""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

from models.ik_berechnung import (
    ABSCHALTZEITEN,
    MOTORSCHUTZ_NENNSTROEME,
    QUERSCHNITTE,
    SCHUTZORGAN_TYPEN,
    SICHERHEITSFAKTOR_DEFAULT,
    berechne,
    laenge_aus_ik,
    nennstroeme,
    parse_querschnitt,
)
from models.querschnitt_berechnung import (
    ISOLIERUNGEN,
    MATERIALIEN,
    NENNSTROEME_STANDARD,
    VERLEGEART_LABEL,
    VERLEGEART_NUR_3L,
    VERLEGEART_OPTIONEN,
    bestimme_querschnitt,
)
from models.leitertypen_tabelle import leitertypen_json
from models.leitertypen_ortsfest_tabelle import leitertypen_ortsfest_json
from models.leitung_pruefung import UV_GRENZWERT_DEFAULT, pruefe_leitung
from models.motoren_tabelle import motoren_json
from models.trafo_tabelle import berechne_einspeisung, trafos_json
from models.sicherungstypen_tabelle import sicherungstypen_info
from models.verlegeart_tabelle import GRUPPEN as VA_GRUPPEN
from models.verlegeart_tabelle import gruppierte_liste, tab3_json

bp = Blueprint("rechner", __name__)


def _f(wert):
    """Formular-/JSON-Wert -> float oder None (leer bleibt leer)."""
    if wert is None:
        return None
    s = str(wert).strip().replace(",", ".")
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return None


_IK_PREFILL_FELDER = (
    "ik_anfang", "rs_anfang", "laenge", "querschnitt", "material", "betriebsstrom",
    "typ", "nennstrom", "abschaltzeit", "sicherheitsfaktor", "adern_parallel",
)


@bp.route("/ik")
def ik_rechner():
    prefill = {k: request.args.get(k) for k in _IK_PREFILL_FELDER if request.args.get(k)}
    return render_template(
        "rechner/ik.html",
        querschnitte=QUERSCHNITTE,
        schutzorgan_typen=SCHUTZORGAN_TYPEN,
        abschaltzeiten=ABSCHALTZEITEN,
        nennstroeme_je_zeit={str(z): nennstroeme(z) for z in ABSCHALTZEITEN},
        nennstroeme_motorschutz=MOTORSCHUTZ_NENNSTROEME,
        sf_default=SICHERHEITSFAKTOR_DEFAULT,
        prefill=prefill,
        sicherungstypen=sicherungstypen_info(),
    )


@bp.route("/ik/api", methods=["POST"])
def ik_api():
    d = request.get_json(silent=True) or request.form

    # Querschnitt: Zahl direkt oder aus Kabel-Freitext ('3x1.5mm²')
    querschnitt = _f(d.get("querschnitt"))
    if querschnitt is None and d.get("kabel"):
        querschnitt = parse_querschnitt(d.get("kabel"))

    sf = _f(d.get("sicherheitsfaktor"))
    if sf is None:
        sf = SICHERHEITSFAKTOR_DEFAULT

    abschaltzeit = _f(d.get("abschaltzeit")) or 0.4

    ergebnis = berechne(
        laenge=_f(d.get("laenge")) or 0,
        querschnitt=querschnitt or 0,
        ik_anfang=_f(d.get("ik_anfang")),
        rs_anfang=_f(d.get("rs_anfang")),
        betriebsstrom=_f(d.get("betriebsstrom")) or 0,
        typ=d.get("typ") or d.get("sicherungstyp") or "",
        nennstrom=_f(d.get("nennstrom")),
        abschaltzeit=abschaltzeit,
        sicherheitsfaktor=sf,
        material=d.get("material") or "cu",
        adern_parallel=int(_f(d.get("adern_parallel")) or 1),
    )
    return jsonify(ergebnis)


@bp.route("/ik/laenge-api", methods=["POST"])
def ik_laenge_api():
    """Rückrechnung: Leitungslänge aus IK-Anfang, gemessenem IK-Ende, Querschnitt."""
    d = request.get_json(silent=True) or request.form

    querschnitt = _f(d.get("querschnitt"))
    if querschnitt is None and d.get("kabel"):
        querschnitt = parse_querschnitt(d.get("kabel"))

    ergebnis = laenge_aus_ik(
        ik_ende=_f(d.get("ik_ende")),
        querschnitt=querschnitt or 0,
        ik_anfang=_f(d.get("ik_anfang")),
        rs_anfang=_f(d.get("rs_anfang")),
        material=d.get("material") or "cu",
        adern_parallel=int(_f(d.get("adern_parallel")) or 1),
    )
    return jsonify(ergebnis)


@bp.route("/querschnitt")
def querschnitt_rechner():
    return render_template(
        "rechner/querschnitt.html",
        verlegeart_optionen=[(k, VERLEGEART_LABEL[k]) for k in VERLEGEART_OPTIONEN],
        verlegeart_nur_3l=sorted(VERLEGEART_NUR_3L),
        isolierungen=ISOLIERUNGEN,
        materialien=MATERIALIEN,
        nennstroeme_standard=NENNSTROEME_STANDARD,
        tab3=tab3_json(),
        va_gruppen=VA_GRUPPEN,
        leitertypen=leitertypen_json(),
        leitertypen_ortsfest=leitertypen_ortsfest_json(),
    )


@bp.route("/verlegeart")
def verlegeart_rechner():
    return render_template(
        "rechner/verlegeart.html",
        gruppen=gruppierte_liste(),
        verlegeart_labels=VERLEGEART_LABEL,
        tab3=tab3_json(),
    )


@bp.route("/motoren")
def motoren_rechner():
    return render_template("rechner/motoren.html", motoren=motoren_json())


@bp.route("/einspeisung")
def einspeisung_rechner():
    return render_template("rechner/einspeisung.html", trafos=trafos_json())


@bp.route("/einspeisung/api", methods=["POST"])
def einspeisung_api():
    d = request.get_json(silent=True) or request.form
    # Eigene Nennleistung (freies Feld) hat Vorrang vor der Dropdown-Auswahl.
    kva = _f(d.get("kva_eigen")) or _f(d.get("kva"))
    ergebnis = berechne_einspeisung(
        kva=kva,
        kabel_laenge=_f(d.get("kabel_laenge")) or 0,
        kabel_querschnitt=_f(d.get("kabel_querschnitt")) or 0,
        adern_parallel=int(_f(d.get("adern_parallel")) or 1),
        material=d.get("material") or "cu",
        trafo_anzahl=int(_f(d.get("trafo_anzahl")) or 1),
        uk_prozent=_f(d.get("uk_prozent")),
        pcu_w=_f(d.get("pcu_w")),
        u_sekundaer=_f(d.get("u_sekundaer")),
    )
    return jsonify(ergebnis)


@bp.route("/querschnitt/api", methods=["POST"])
def querschnitt_api():
    d = request.get_json(silent=True) or request.form
    ergebnis = bestimme_querschnitt(
        strom=_f(d.get("strom")) or 0,
        isolierung=d.get("isolierung") or "pvc",
        leiter=int(_f(d.get("leiter")) or 3),
        material=d.get("material") or "cu",
        verlegeart=d.get("verlegeart") or "B2",
        umgebungstemp=_f(d.get("umgebungstemp")) if _f(d.get("umgebungstemp")) is not None else 30.0,
        anzahl_kreise=int(_f(d.get("anzahl_kreise")) or 1),
    )
    return jsonify(ergebnis)


_LEITUNG_PREFILL_FELDER = (
    "querschnitt", "laenge", "material", "leiter", "typ", "nennstrom",
    "abschaltzeit", "verlegeart", "isolierung", "umgebungstemp", "anzahl_kreise",
    "ik_anfang", "rs_anfang", "betriebsstrom", "uv_grenzwert", "sicherheitsfaktor",
    "adern_parallel",
)


@bp.route("/leitung")
def leitung_rechner():
    prefill = {k: request.args.get(k) for k in _LEITUNG_PREFILL_FELDER if request.args.get(k)}
    return render_template(
        "rechner/leitung.html",
        verlegeart_optionen=[(k, VERLEGEART_LABEL[k]) for k in VERLEGEART_OPTIONEN],
        verlegeart_nur_3l=sorted(VERLEGEART_NUR_3L),
        isolierungen=ISOLIERUNGEN,
        materialien=MATERIALIEN,
        schutzorgan_typen=SCHUTZORGAN_TYPEN,
        abschaltzeiten=ABSCHALTZEITEN,
        nennstroeme_je_zeit={str(z): nennstroeme(z) for z in ABSCHALTZEITEN},
        nennstroeme_motorschutz=MOTORSCHUTZ_NENNSTROEME,
        querschnitte=QUERSCHNITTE,
        sf_default=SICHERHEITSFAKTOR_DEFAULT,
        uv_grenzwert_default=UV_GRENZWERT_DEFAULT,
        tab3=tab3_json(),
        va_gruppen=VA_GRUPPEN,
        leitertypen=leitertypen_json(),
        leitertypen_ortsfest=leitertypen_ortsfest_json(),
        sicherungstypen=sicherungstypen_info(),
        prefill=prefill,
    )


@bp.route("/leitung/api", methods=["POST"])
def leitung_api():
    d = request.get_json(silent=True) or request.form
    querschnitt = _f(d.get("querschnitt"))
    if querschnitt is None and d.get("kabel"):
        querschnitt = parse_querschnitt(d.get("kabel"))
    ergebnis = pruefe_leitung(
        querschnitt=querschnitt or 0,
        laenge=_f(d.get("laenge")) or 0,
        typ=d.get("typ") or d.get("sicherungstyp") or "",
        nennstrom=_f(d.get("nennstrom")),
        isolierung=d.get("isolierung") or "pvc",
        material=d.get("material") or "cu",
        verlegeart=d.get("verlegeart") or "B2",
        leiter=int(_f(d.get("leiter")) or 3),
        umgebungstemp=_f(d.get("umgebungstemp")) if _f(d.get("umgebungstemp")) is not None else 30.0,
        anzahl_kreise=int(_f(d.get("anzahl_kreise")) or 1),
        abschaltzeit=_f(d.get("abschaltzeit")) or 0.4,
        betriebsstrom=_f(d.get("betriebsstrom")),
        ik_anfang=_f(d.get("ik_anfang")),
        rs_anfang=_f(d.get("rs_anfang")),
        sicherheitsfaktor=_f(d.get("sicherheitsfaktor")) or SICHERHEITSFAKTOR_DEFAULT,
        uv_grenzwert=_f(d.get("uv_grenzwert")) or UV_GRENZWERT_DEFAULT,
        adern_parallel=int(_f(d.get("adern_parallel")) or 1),
    )
    return jsonify(ergebnis)
