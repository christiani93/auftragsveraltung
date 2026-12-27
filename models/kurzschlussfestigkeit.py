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
