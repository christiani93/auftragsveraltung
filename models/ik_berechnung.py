"""Kurzschlussstrom- (IK) und Spannungsabfall-Berechnung.

Nachbau des gewohnten Excel-Rechenblatts (Berechnung_IK). Alle vier Blätter
nutzen dieselbe Formel — sie unterscheiden sich nur im Eingang (Startwert als
gemessener Kurzschlussstrom IK_Anfang oder als Schleifenwiderstand Rs).

Grundmodell (einphasig, L-PE/L-N):
    Rs_anfang   = U / IK_anfang                     (falls IK gegeben)
    R_leiter    = rho * Laenge / Querschnitt        (einfache Strecke)
    R_schleife  = 2 * R_leiter                       (Hin- und Rückleiter)
    Rs_total    = Rs_anfang + R_schleife
    IK_ende     = U / Rs_total
    IK_min      = IK_ende * Sicherheitsfaktor         (Mess-/Temperatur-Reserve)
    UV_1ph      = I_betrieb * R_schleife              (Spannungsabfall)
    UV_3ph      = UV_1ph * sqrt(3)/2
    UV%_1ph     = UV_1ph / U * 100
    UV%_3ph     = UV_3ph / 400 * 100

Bewertung: IK_min >= Auslösestrom (aus der Tabelle, abhängig von Schutzorgan-
Typ, Nennstrom und geforderter Abschaltzeit). Gleichwertig: IK_ende >=
Auslösestrom / Sicherheitsfaktor.

Gilt wenn Messgerätefehler < 5 %, Impedanzmessung und kompensierte Messleitungen.
"""
from __future__ import annotations

import math
import re
from typing import Optional

# Nennspannung Leiter-Neutral (einphasig)
U_NENN = 230.0
# Leiter-Leiter (dreiphasig), nur für den UV%-Bezug
U_NENN_3PH = 400.0

# Spezifischer Widerstand [Ohm*mm²/m] — Kupfer wie im Excel (0.0175).
RHO = {
    "cu": 0.0175,
    "al": 0.0286,
}

SICHERHEITSFAKTOR_DEFAULT = 0.66  # 2/3-Regel für gemessene Werte

# Leiterquerschnitte [mm²] — Reihe bis 240 (aus dem Daten-Blatt).
QUERSCHNITTE = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240]

# Geforderte Abschaltzeiten [s].
ABSCHALTZEITEN = [0.4, 5.0]

# Schutzorgan-Typen (Tabellen-Spalten). Reihenfolge = Anzeige-Reihenfolge.
# FI-LS (RCBO) schaltet bei Kurzschluss über denselben magnetischen Auslöser wie
# ein reiner LS gleicher Charakteristik -- der FI-Teil ist nur für den Fehler-
# strom zuständig und daher für IK/Kurzschlussfestigkeit irrelevant. FI-LS teilt
# sich deshalb bewusst die Tabellen-Spalte (Index) des gleichnamigen LS.
SCHUTZORGAN_TYPEN = {
    "diazed": "DIAZED träge",
    "nh": "NH gG/gL",
    "lsb": "LS Char. B",
    "lsc": "LS Char. C",
    "lsd": "LS Char. D",
    "filsb": "FI-LS Char. B",
    "filsc": "FI-LS Char. C",
    "filsd": "FI-LS Char. D",
    "motorschutz": "Motorschutzschalter",
}

# Geräteklassen für die thermische Kurzschlussfestigkeit (Bedingung 4):
#  * Schmelzsicherungen (Sicherung): thermisch massgeblich ist der minimale
#    Kurzschlussstrom; das Durchlass-I²t ist im Betriebsbereich monoton fallend
#    mit steigendem Strom -> Worst Case am Auslöse-Grenzstrom.
#  * LS/FI-LS/Motorschutz (momentane, magnetische Auslösung): oberhalb des
#    magnetischen Ansprechstroms Abschaltung "momentan" (<= 0,1 s nach IEC
#    60898/60947).
SICHERUNGS_TYPEN = {"diazed", "nh"}
MOMENTAN_TYPEN = {"lsb", "lsc", "lsd", "filsb", "filsc", "filsd", "motorschutz"}

# Erforderlicher Auslösestrom [A], damit das Schutzorgan innert der geforderten
# Zeit abschaltet. None = Kombination existiert nicht (im Excel "fehler").
# Reihenfolge je Nennstrom: diazed, nh, lsb, lsc, lsd
_TABELLE_5S = {
    6:   (20, 30, 30, 60, None),
    10:  (40, 47, 50, 80, 100),
    13:  (None, 60, 65, 90, 100),
    16:  (60, 70, 80, 100, 110),
    20:  (75, 85, 100, 150, 150),
    25:  (100, 118, 125, 170, 170),
    32:  (150, 156, 160, 220, 220),
    40:  (160, 200, 200, 250, 250),
    50:  (220, 260, 250, 300, 300),
    63:  (280, 350, 315, 500, 500),
    80:  (380, 452, 400, 500, 520),
    100: (480, 573, 500, 600, 650),
    125: (None, 750, 625, 750, 820),
    160: (None, 995, None, None, None),
    200: (None, 1290, None, None, None),
    250: (None, 1665, None, None, None),
    315: (None, 2080, None, None, None),
    400: (None, 2720, None, None, None),
    500: (None, 3580, None, None, None),
    630: (None, 5100, None, None, None),
}
_TABELLE_04S = {
    6:  (35, 47, 30, 60, 120),
    10: (55, 80, 50, 100, 200),
    13: (None, 100, 65, 130, 260),
    16: (80, 123, 80, 160, 320),
    20: (120, 156, 100, 200, 400),
    25: (160, 213, 125, 250, 500),
    32: (240, 270, 160, 320, 640),
    40: (280, 360, 200, 400, 800),
    50: (350, 479, 250, 500, 1000),
    63: (510, 622, 315, 630, 1260),
}

# FI-LS teilt sich die Spalte des gleichnamigen LS (siehe SCHUTZORGAN_TYPEN oben).
_TYP_INDEX = {"diazed": 0, "nh": 1, "lsb": 2, "lsc": 3, "lsd": 4, "filsb": 2, "filsc": 3, "filsd": 4}

# Motorschutzschalter (MST/MPCB): für die Abschalt-/Kurzschlussbewertung ist nur
# die magnetische (momentane) Auslösung massgeblich. Schlüssel = oberer Wert des
# thermischen Einstellbereichs [A] -> magnetischer Auslösestrom [A] (Technik-
# Tabelle "Auslöseströme von Motorschutzschaltern"). Unabhängig von der
# geforderten Abschaltzeit, da momentan ausgelöst wird.
_MOTORSCHUTZ_MAGNETISCH = {
    0.16: 1.6, 0.25: 2.5, 0.4: 4.0, 0.63: 6.3, 1.0: 12.0, 1.6: 19.0,
    2.5: 30.0, 4.0: 48.0, 6.3: 75.0, 9.0: 108.0, 12.5: 150.0, 16.0: 192.0,
    20.0: 240.0, 25.0: 300.0,
}
MOTORSCHUTZ_NENNSTROEME = sorted(_MOTORSCHUTZ_MAGNETISCH.keys())


def _tabelle(abschaltzeit: float) -> dict:
    return _TABELLE_04S if float(abschaltzeit) <= 0.4 else _TABELLE_5S


def motorschutz_einstellwert(nennstrom) -> Optional[float]:
    """Gewählter Motorschutz-Einstellwert [A] zu einem Motor-Nennstrom.

    Der Motorschutzschalter wird auf den Motor-Nennstrom eingestellt; gibt es
    keinen exakten Einstellwert in der Reihe, wählt man das nächstgrössere Gerät
    (kleinster Einstellwert >= Motor-Nennstrom). None, wenn der Motor-Nennstrom
    über dem grössten Einstellwert liegt (kein passender Motorschutzschalter)."""
    try:
        n = float(nennstrom)
    except (TypeError, ValueError):
        return None
    groesser = [k for k in MOTORSCHUTZ_NENNSTROEME if k >= n - 1e-9]
    return min(groesser) if groesser else None


def _motorschutz_magnetisch(nennstrom) -> Optional[float]:
    """Magnetischer Auslösestrom [A] zum nächstgrösseren thermischen Einstellwert."""
    einstellwert = motorschutz_einstellwert(nennstrom)
    return _MOTORSCHUTZ_MAGNETISCH.get(einstellwert) if einstellwert is not None else None


def nennstroeme(abschaltzeit: float) -> list[int]:
    """Verfügbare Nennströme [A] für die gewählte Abschaltzeit (Sicherungen/LS)."""
    return sorted(_tabelle(abschaltzeit).keys())


def ist_sicherung(typ: str) -> bool:
    return normalisiere_typ(typ) in SICHERUNGS_TYPEN


def momentan_ausloesestrom(typ: str, nennstrom: float) -> Optional[float]:
    """Strom [A], ab dem das Schutzorgan "momentan" (magnetisch, <= 0,1 s)
    auslöst. Für LS = Auslösestrom der 0,4-s-Tabelle (≙ magnetischer
    Ansprechstrom), für Motorschutz = magnetischer Auslösestrom. None für
    Sicherungen (keine magnetische Momentauslösung)."""
    t = normalisiere_typ(typ)
    if t == "motorschutz":
        return _motorschutz_magnetisch(nennstrom)
    if t in MOMENTAN_TYPEN:
        return erforderlicher_ik(t, nennstrom, 0.4)
    return None


def erforderlicher_ik(typ: str, nennstrom: float, abschaltzeit: float) -> Optional[float]:
    """Erforderlicher Auslösestrom [A] oder None, wenn die Kombination nicht
    existiert (z.B. DIAZED 13 A oder LS über 125 A)."""
    t = normalisiere_typ(typ)
    if t == "motorschutz":
        # Magnetische Auslösung schaltet momentan ab -> derselbe Grenzstrom
        # erfüllt sowohl 0,4 s als auch 5 s.
        return _motorschutz_magnetisch(nennstrom)
    idx = _TYP_INDEX.get(t)
    if idx is None:
        return None
    try:
        n = int(round(float(nennstrom)))
    except (TypeError, ValueError):
        return None
    zeile = _tabelle(abschaltzeit).get(n)
    if not zeile:
        return None
    return zeile[idx]


def normalisiere_typ(typ: Optional[str]) -> str:
    """Freitext-Schutzorgan ('FI-LS C', 'NH', 'Diazed') -> Tabellen-Schlüssel.

    LS ohne erkennbare Charakteristik wird als LS-C angenommen (häufigster Fall).
    Rückgabe '' wenn nicht zuordenbar.
    """
    if not typ:
        return ""
    t = str(typ).strip().lower()
    if "motor" in t or "mst" in t or "mpcb" in t:
        return "motorschutz"
    if "diazed" in t or "diaz" in t:
        return "diazed"
    if t.startswith("nh") or "gg" in t or "gl" in t:
        return "nh"
    # explizite Tabellen-Schlüssel direkt durchlassen
    if t in _TYP_INDEX:
        return t
    # Charakteristik aus dem Text ziehen (B/C/D)
    m = re.search(r"\b([bcd])\b", t) or re.search(r"(?:ls|char|charakteristik)[^a-z]*([bcd])", t)
    # FI-LS/RCBO vor dem reinen LS-Fallback prüfen ("FI-LS" enthält selbst "ls").
    if "rcbo" in t or ("fi" in t and "ls" in t):
        return "fils" + (m.group(1) if m else "c")  # ohne Charakteristik -> C annehmen
    if m:
        return "ls" + m.group(1)
    if "ls" in t:
        return "lsc"  # LS ohne Charakteristik -> C annehmen
    return ""


def parse_querschnitt(text) -> Optional[float]:
    """Querschnitt [mm²] aus Freitext wie '3x1.5mm²', 'TT 5x2.5', '16'
    herausziehen. Nimmt die Zahl direkt vor einem optionalen 'mm²', sonst die
    letzte Zahl im Text."""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return float(text)
    s = str(text).replace(",", ".")
    # bevorzugt die Zahl unmittelbar vor mm/mm²
    m = re.search(r"(\d+(?:\.\d+)?)\s*mm", s, re.IGNORECASE)
    if not m:
        zahlen = re.findall(r"\d+(?:\.\d+)?", s)
        if not zahlen:
            return None
        # bei 'AxB' (z.B. 3x1.5) ist der Querschnitt die zweite Zahl
        m_ax = re.search(r"\d+(?:\.\d+)?\s*[x×]\s*(\d+(?:\.\d+)?)", s, re.IGNORECASE)
        return float(m_ax.group(1)) if m_ax else float(zahlen[-1])
    return float(m.group(1))


def laenge_aus_ik(
    *,
    ik_ende: Optional[float],
    querschnitt: float,
    ik_anfang: Optional[float] = None,
    rs_anfang: Optional[float] = None,
    material: str = "cu",
    adern_parallel: int = 1,
) -> dict:
    """Rückrechnung: Leitungslänge [m] aus gemessenem IK am Ende.

    Invers zu :func:`berechne`:
        Rs_anfang  = U / IK_anfang           (oder direkt Rs angegeben)
        Rs_total   = U / IK_ende
        R_schleife = Rs_total - Rs_anfang
        Laenge     = R_schleife * (Querschnitt · Adern∥) / (2 * rho)
    """
    rho = RHO.get(str(material).lower(), RHO["cu"])
    querschnitt = float(querschnitt or 0)
    n_parallel = max(int(adern_parallel or 1), 1)
    querschnitt_wirksam = querschnitt * n_parallel

    fehler = []
    if rs_anfang is not None and rs_anfang != "":
        rs0 = float(rs_anfang)
    elif ik_anfang:
        rs0 = U_NENN / float(ik_anfang)
    else:
        rs0 = None
        fehler.append("Startwert fehlt (IK am Anfang oder Rs angeben).")

    rs_total = U_NENN / float(ik_ende) if ik_ende else None
    if not ik_ende:
        fehler.append("IK am Ende (gemessen) fehlt.")
    if querschnitt <= 0:
        fehler.append("Querschnitt fehlt oder ist 0.")

    laenge = r_schleife = None
    if rs0 is not None and rs_total is not None and querschnitt > 0:
        r_schleife = rs_total - rs0
        if r_schleife <= 0:
            fehler.append(
                "IK am Ende ist ≥ IK am Anfang — dazwischen liegt (rechnerisch) "
                "keine Leitung. IK-Ende/Querschnitt prüfen."
            )
        else:
            laenge = r_schleife * querschnitt_wirksam / (2 * rho)

    return {
        "eingang": {
            "ik_anfang": ik_anfang,
            "rs_anfang": rs_anfang,
            "ik_ende": ik_ende,
            "querschnitt": querschnitt,
            "material": str(material).lower(),
        },
        "rs_anfang": rs0,
        "rs_total": rs_total,
        "r_schleife": r_schleife,
        "laenge": laenge,
        "fehler": fehler,
    }


def berechne(
    *,
    laenge: float,
    querschnitt: float,
    ik_anfang: Optional[float] = None,
    rs_anfang: Optional[float] = None,
    betriebsstrom: float = 0.0,
    typ: str = "",
    nennstrom: Optional[float] = None,
    abschaltzeit: float = 0.4,
    sicherheitsfaktor: float = SICHERHEITSFAKTOR_DEFAULT,
    material: str = "cu",
    adern_parallel: int = 1,
) -> dict:
    """Vollständige IK-/UV-Berechnung einer Leitung.

    Startwert entweder als ``ik_anfang`` [A] (Kurzschlussstrom am Anfang) oder
    ``rs_anfang`` [Ohm] (Schleifenwiderstand am Anfang). Gibt ein Dict mit allen
    Zwischen- und Endwerten sowie der Bewertung zurück.

    ``adern_parallel`` > 1: parallel verlegte Adern je Leiter. ``querschnitt`` ist
    der EINZELADER-Querschnitt; der wirksame Schleifenwiderstand (und damit IK und
    Spannungsabfall) rechnet mit dem Gesamtquerschnitt = Einzelader × Anzahl.
    """
    rho = RHO.get(str(material).lower(), RHO["cu"])
    laenge = float(laenge or 0)
    querschnitt = float(querschnitt or 0)
    betriebsstrom = float(betriebsstrom or 0)
    sf = float(sicherheitsfaktor or SICHERHEITSFAKTOR_DEFAULT)
    n_parallel = max(int(adern_parallel or 1), 1)
    querschnitt_wirksam = querschnitt * n_parallel

    fehler = []
    if querschnitt <= 0:
        fehler.append("Querschnitt fehlt oder ist 0.")

    # Start-Schleifenwiderstand bestimmen
    if rs_anfang is not None and rs_anfang != "":
        rs0 = float(rs_anfang)
    elif ik_anfang:
        rs0 = U_NENN / float(ik_anfang)
    else:
        rs0 = None
        fehler.append("Startwert fehlt (IK am Anfang oder Rs angeben).")

    r_leiter = rho * laenge / querschnitt_wirksam if querschnitt_wirksam > 0 else None
    r_schleife = 2 * r_leiter if r_leiter is not None else None

    ik_ende = ik_min = None
    rs_total = None
    if rs0 is not None and r_schleife is not None:
        rs_total = rs0 + r_schleife
        ik_ende = U_NENN / rs_total if rs_total > 0 else None
        if ik_ende is not None:
            ik_min = ik_ende * sf

    # Spannungsabfall
    uv_1ph = uv_3ph = uv_proz_1ph = uv_proz_3ph = None
    if r_schleife is not None:
        uv_1ph = betriebsstrom * r_schleife
        uv_3ph = uv_1ph * math.sqrt(3) / 2
        uv_proz_1ph = uv_1ph / U_NENN * 100
        uv_proz_3ph = uv_3ph / U_NENN_3PH * 100

    # Anforderung aus der Tabelle
    erforderlich = erforderlicher_ik(typ, nennstrom, abschaltzeit) if (typ and nennstrom) else None
    # Was IK_ende (vor Sicherheitsfaktor) mindestens sein müsste
    erforderlich_ik_ende = (erforderlich / sf) if (erforderlich and sf) else None

    bestanden = None
    if erforderlich is not None and ik_min is not None:
        bestanden = ik_min >= erforderlich

    return {
        "eingang": {
            "laenge": laenge,
            "querschnitt": querschnitt,
            "betriebsstrom": betriebsstrom,
            "typ": normalisiere_typ(typ),
            "typ_label": SCHUTZORGAN_TYPEN.get(normalisiere_typ(typ), ""),
            "nennstrom": nennstrom,
            "abschaltzeit": abschaltzeit,
            "sicherheitsfaktor": sf,
            "material": str(material).lower(),
            "adern_parallel": n_parallel,
            # Bei Motorschutz: gewählter (nächstgrösserer) Einstellwert zum Motor-
            # Nennstrom; sonst None.
            "motorschutz_einstellwert": (
                motorschutz_einstellwert(nennstrom)
                if normalisiere_typ(typ) == "motorschutz" and nennstrom else None
            ),
        },
        "rs_anfang": rs0,
        "r_leiter": r_leiter,
        "r_schleife": r_schleife,
        "rs_total": rs_total,
        "ik_ende": ik_ende,
        "ik_min": ik_min,
        "uv_1ph": uv_1ph,
        "uv_3ph": uv_3ph,
        "uv_prozent_1ph": uv_proz_1ph,
        "uv_prozent_3ph": uv_proz_3ph,
        "erforderlich": erforderlich,
        "erforderlich_ik_ende": erforderlich_ik_ende,
        "bestanden": bestanden,
        "fehler": fehler,
    }
