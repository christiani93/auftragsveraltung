"""DIAZED- und NH-Sicherungen: Kennfarben und Baugrössen.

Quelle Diazed (exakt, Siemens "Sicherungssysteme TechnikFibel", Tabelle 3.3
Schraubsicherungssysteme + Tabelle 4.2.2 Farbkennzeichnung der D-Sicherungen):
Diazed/Neozed sind nach NENNSTROM farbig gekennzeichnet (Kennmelder), unabhängig
von der Baugrösse. Baugrösse (Gewinde) richtet sich nach dem Nennstrom:
  DII (E27) 2-25 A, DIII (E33) 35-63 A, DIV (G1") 80-100 A.

NH-Sicherungen sind DAGEGEN NICHT nach Nennstrom farbig gekennzeichnet — ihre
Farbkennzeichnung (Tabelle 4.2.1) codiert Bemessungsspannung/Betriebsklasse
(gG/aM/gTr/gB), nicht den Strom. Nennstrom erkennt man am Aufdruck. Die
Baugrösse (NH00 - NH4a) richtet sich nach dem Nennstrom, die Bereiche
überlappen herstellerabhängig etwas (Sicherungseinsätze eines Nennstroms
passen oft in mehrere benachbarte Baugrössen) — Angaben hier sind
Richtwerte; exakt genormt sind die MAXIMALEN Bemessungsströme der
Sicherungsunterteile (IEC 60269-2): 00=160 A, 1=250 A, 2=400 A, 3=630 A.
"""
from __future__ import annotations

from typing import Optional

# Kennfarbe je Nennstrom [A] — gilt für DIAZED UND NEOZED gleichermassen.
DIAZED_FARBEN: dict[int, str] = {
    2: "rosa",
    4: "braun",
    6: "grün",
    10: "rot",
    13: "schwarz",
    16: "grau",
    20: "blau",
    25: "gelb",
    35: "schwarz",
    50: "weiss",
    63: "kupfer",
    80: "silber",
    100: "rot",
}

# Baugrösse (Gewinde) je Nennstrombereich.
DIAZED_GROESSEN = [
    {"groesse": "DII", "gewinde": "E27", "von": 2, "bis": 25},
    {"groesse": "DIII", "gewinde": "E33", "von": 35, "bis": 63},
    {"groesse": "DIV", "gewinde": "G 1\"", "von": 80, "bis": 100},
]

# NH-Baugrösse je (ungefährem) Nennstrombereich [A]. Obergrenzen exakt nach
# IEC 60269-2 (Bemessungsstrom Sicherungsunterteil), Untergrenzen Richtwert.
NH_GROESSEN = [
    {"groesse": "NH00 / NH000", "von": 2, "bis": 160},
    {"groesse": "NH1", "von": 25, "bis": 250},
    {"groesse": "NH2", "von": 32, "bis": 400},
    {"groesse": "NH3", "von": 100, "bis": 630},
    {"groesse": "NH4a", "von": 315, "bis": 1000},
]

# NH-Kennfarben nach Betriebsklasse (NICHT nach Nennstrom!). gG ist die für
# Kabel-/Leitungsschutz übliche Klasse; ihre Farbe hängt von der Bemessungs-
# spannung ab (Tabelle 4.2.1). aM/gTr/gB sind unabhängig von der Spannung
# durchgehend in einer Farbe gekennzeichnet (Motor-/Halbleiterschutz etc.).
NH_FARBEN_GG_SPANNUNG: dict[int, str] = {
    400: "blau (alt. schwarz)",
    500: "weiss/neutral",
    690: "schwarz",
    1000: "grün",
}
NH_FARBEN_KLASSE: dict[str, str] = {
    "aM": "grün",
    "gTr": "braun",
    "gB": "rot",
}


def diazed_farbe(nennstrom) -> Optional[str]:
    try:
        return DIAZED_FARBEN.get(int(round(float(nennstrom))))
    except (TypeError, ValueError):
        return None


def _groesse_fuer_strom(groessen: list[dict], nennstrom) -> Optional[dict]:
    try:
        n = float(nennstrom)
    except (TypeError, ValueError):
        return None
    for g in groessen:
        if g["von"] <= n <= g["bis"]:
            return g
    return None


def diazed_groesse(nennstrom) -> Optional[dict]:
    return _groesse_fuer_strom(DIAZED_GROESSEN, nennstrom)


def nh_groesse(nennstrom) -> Optional[dict]:
    return _groesse_fuer_strom(NH_GROESSEN, nennstrom)


def sicherungstypen_info() -> dict:
    """Alle Referenzdaten gebündelt für die Rechner-Templates (JSON an den Client)."""
    return {
        "diazed_farben": DIAZED_FARBEN,
        "diazed_groessen": DIAZED_GROESSEN,
        "nh_groessen": NH_GROESSEN,
        "nh_farben_gg_spannung": NH_FARBEN_GG_SPANNUNG,
        "nh_farben_klasse": NH_FARBEN_KLASSE,
    }
