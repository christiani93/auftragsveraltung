"""NIN SN 411000:2025, Kap. 4.3.1 Tabelle 2 — Faktor k für die thermische
Kurzschlussfestigkeit von Leitern (adiabatische Erwärmung).

    t = (k * S / I)²

    t  Zulässige Kurzschlussdauer [s]
    S  Leiterquerschnitt [mm²]
    I  Kurzschlussstrom [A] (Effektivwert)
    k  Faktor je Leitermaterial + Isolierstoff (Anfangs-/Endtemperatur)

Ergänzt die bestehende Abschaltbedingung (Schutzorgan löst rechtzeitig aus,
siehe models.ik_berechnung.erforderlicher_ik) um die Frage, ob der LEITER
SELBST die Kurzschlussenergie während der Abschaltzeit thermisch übersteht.
Nur die beiden Isolierstoff-Klassen, die der Querschnitt-/Leitungs-Rechner
kennt (PVC 70 °C, VPE/EPR vernetzt 90 °C), sind hier hinterlegt — die übrigen
Spalten der Tabelle (Gummi, mineralisoliert) sind nicht Teil des Rechners.

Bei PVC unterscheidet die Norm zusätzlich nach Leiterquerschnitt (≤300 mm² /
>300 mm², wegen niedrigerer zulässiger Endtemperatur bei grossen Querschnitten).
"""
from __future__ import annotations

from typing import Optional

# k-Faktoren: {isolierung: {material: (k_bis_300mm2, k_ueber_300mm2)}}
# PVC 70°C: Kupfer 115/103, Aluminium 76/68 (Endtemp. 160°C / 140°C).
# VPE/EPR vernetzt (90°C, "EPR XLPE vernetzt" in Tab. 2): Kupfer 143, Aluminium 94
# (keine Grössenabhängigkeit in der Norm-Tabelle -> gleicher Wert für beide Spalten).
_K_FAKTOREN = {
    "pvc": {"cu": (115, 103), "al": (76, 68)},
    "vpe": {"cu": (143, 143), "al": (94, 94)},
}

_QUERSCHNITT_SCHWELLE_MM2 = 300


def k_faktor(isolierung: str, material: str, querschnitt: float) -> Optional[float]:
    """k-Faktor für NIN 4.3.1 Tabelle 2, oder None wenn Isolierung/Material
    nicht hinterlegt sind."""
    zeile = _K_FAKTOREN.get(str(isolierung or "").lower())
    if not zeile:
        return None
    werte = zeile.get(str(material or "").lower())
    if not werte:
        return None
    return werte[0] if float(querschnitt or 0) <= _QUERSCHNITT_SCHWELLE_MM2 else werte[1]


def pruefe_kurzschlussfestigkeit(
    *,
    isolierung: str,
    material: str,
    querschnitt: float,
    ik: Optional[float],
    abschaltzeit: float,
) -> Optional[dict]:
    """Prüft, ob der Leiter den Kurzschlussstrom `ik` während `abschaltzeit`
    thermisch übersteht: zulässige Dauer t = (k*S/I)² muss >= abschaltzeit sein.

    None, wenn k-Faktor oder Kurzschlussstrom fehlen (nicht bewertbar).

    Einfache Variante (fester Strom + feste Zeit). Für die geräteklassen-
    abhängige Bewertung in der Leitungsprüfung siehe
    :func:`pruefe_leiter_kurzschluss`.
    """
    k = k_faktor(isolierung, material, querschnitt)
    querschnitt = float(querschnitt or 0)
    if k is None or not ik or querschnitt <= 0:
        return None
    t_zulaessig = (k * querschnitt / float(ik)) ** 2
    return {
        "k": k,
        "t_zulaessig": round(t_zulaessig, 3),
        "abschaltzeit": float(abschaltzeit or 0),
        "bestanden": t_zulaessig >= float(abschaltzeit or 0),
    }


# Grenzwert der "momentanen" (magnetischen) Auslösung von LS-/Motorschutz-
# schaltern nach IEC 60898 / 60947: oberhalb des magnetischen Ansprechstroms
# schalten sie innert höchstens 0,1 s ab. Für den thermischen Nachweis des
# Leiters wird diese tatsächliche (kurze) Zeit angesetzt statt der vollen
# Berührungsschutz-Abschaltzeit (0,4 s / 5 s).
T_MOMENTAN_S = 0.1


def pruefe_leiter_kurzschluss(
    *,
    isolierung: str,
    material: str,
    querschnitt: float,
    typ: str,
    ist_sicherung: bool,
    erforderlich: Optional[float],
    i_momentan: Optional[float],
    ik_ende: Optional[float],
    abschaltzeit: float,
) -> Optional[dict]:
    """Thermische Kurzschlussfestigkeit des Leiters, geräteklassen-abhängig.

    Massgeblicher Prüfstrom `I` und Prüfzeit `t`:

    * **Sicherungen (gG — DIAZED/NH):** thermischer Worst Case ist der kleinste
      Kurzschlussstrom; das Durchlass-I²t fällt im Betriebsbereich monoton mit
      steigendem Strom. Der ungünstigste Punkt ≥ Auslöse-Grenzstrom ist daher der
      Auslöse-Grenzstrom selbst (``erforderlich``) bei der geforderten
      Abschaltzeit. -> ``I = erforderlich``, ``t = abschaltzeit``.

    * **LS/Motorschutz:** liegt der Kurzschlussstrom am Leitungsende über dem
      magnetischen Ansprechstrom (``i_momentan``), wird momentan (<= 0,1 s)
      abgeschaltet. -> ``I = ik_ende``, ``t = 0,1 s``. Liegt er darunter (nur
      thermische Auslösung), konservativ ``t = abschaltzeit``.

    Bestanden, wenn die zulässige Dauer ``t_zul = (k·S/I)²`` >= ``t`` ist.
    None, wenn nicht bewertbar (k-Faktor/Strom fehlt).
    """
    k = k_faktor(isolierung, material, querschnitt)
    querschnitt = float(querschnitt or 0)
    if k is None or querschnitt <= 0:
        return None

    if ist_sicherung:
        if not erforderlich:
            return None
        i_pruef = float(erforderlich)
        t_pruef = float(abschaltzeit or 0)
        methode = "sicherung"
    else:
        if not ik_ende:
            return None
        i_pruef = float(ik_ende)
        if i_momentan and ik_ende >= float(i_momentan):
            t_pruef = T_MOMENTAN_S
            methode = "ls_momentan"
        else:
            t_pruef = float(abschaltzeit or 0)
            methode = "ls_thermisch"

    if i_pruef <= 0 or t_pruef <= 0:
        return None
    t_zulaessig = (k * querschnitt / i_pruef) ** 2
    bestanden = t_zulaessig >= t_pruef
    ergebnis = {
        "k": k,
        "t_zulaessig": round(t_zulaessig, 3),
        "i_pruef": round(i_pruef, 0),
        "t_pruef": t_pruef,
        "methode": methode,
        # Rückwärtskompatibel: viele Views lesen noch "abschaltzeit"
        "abschaltzeit": t_pruef,
        "bestanden": bestanden,
    }
    # Hinweis nur im relevanten Grenzfall: momentane LS/Motor-Auslösung, die mit
    # der konservativen 0,1-s-Annahme NICHT besteht — hier kann der tatsächliche
    # Hersteller-I²t-Durchlasswert (strombegrenzend) den Leiter noch retten.
    if methode == "ls_momentan" and not bestanden:
        ergebnis["warnung"] = (
            "Mit konservativen 0,1 s gerechnet. Strombegrenzende LS/Motorschutz"
            "schalter begrenzen die Durchlassenergie stark — für den Grenzfall den "
            "Hersteller-I²t (Durchlasswert) heranziehen."
        )
    return ergebnis
