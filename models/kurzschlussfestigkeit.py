"""NIN SN 411000:2025, Kap. 4.3.1 Tabelle 2 — Faktor k für die thermische
Kurzschlussfestigkeit von Leitern (adiabatische Erwärmung).

    t = (k * S / I)²

    t  Zulässige Kurzschlussdauer [s]
    S  Leiterquerschnitt [mm²]
    I  Kurzschlussstrom [A] (Effektivwert)
    k  Faktor je Leitermaterial + Isolierstoff (Anfangs-/Endtemperatur)

Ergänzt die bestehende Abschaltbedingung (Schutzorgan löst rechtzeitig aus,
siehe models.ik_berechnung.erforderlicher_ik) um die Frage, ob der LEITER
SELBST die durchgelassene Kurzschlussenergie I²t thermisch übersteht:

    Kriterium (Energie):   I²t_durchlass  ≤  (k · S)²   [A²s]

Für Sicherungen (gG — NH/Diazed) wird im strombegrenzenden Bereich der echte
katalogisierte Durchlasswert (Ausschaltintegral, SIBA/IEC 60269-2, siehe
:func:`durchlass_i2t`) verwendet, darunter die konservative Zeitbetrachtung am
Auslöse-Grenzstrom. Für LS/Motorschutz die magnetische Momentauslösezeit. Siehe
:func:`pruefe_leiter_kurzschluss`.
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


# --- NH/Diazed gG Durchlass-Energie (I²t) --------------------------------------
# Betriebsklasse gG nach IEC 60269-2 / VDE 0636-2. Zahlenwerte: SIBA LV-Katalog
# 2019 (NH-Sicherungseinsätze gG, 500 V). Die I²t-Werte hängen NUR vom Bemessungs-
# strom In ab, nicht von der Baugrösse — NH000/00 und NH1/2/3 tragen bei gleichem
# In identische Werte. Da Diazed/Neozed derselben gG-Familie angehören und
# dieselben IEC-60269-gG-Durchlassgrenzen erfüllen, werden dieselben Werte auch
# für Diazed gG verwendet (deutlich genauer als das Ablesen der Log-Log-Abschmelz-
# kurve, die für Diazed nur grafisch vorliegt).
#
#   In [A] -> (Schmelzintegral, Ausschaltintegral@254V, Ausschaltintegral@440V) [A²s]
#   Schmelzintegral   = pre-arcing I²t (Aufschmelzen, spannungsunabhängig)
#   Ausschaltintegral = total I²t (inkl. Lichtbogen, spannungsabhängig)
_GG_I2T = {
    6:   (36, 75, 130),
    10:  (230, 320, 560),
    16:  (420, 490, 810),
    20:  (760, 910, 1480),
    25:  (1440, 1780, 2890),
    32:  (2600, 3360, 5630),
    35:  (3100, 4770, 7610),
    40:  (4700, 6750, 11300),
    50:  (5900, 8340, 13600),
    63:  (10300, 16200, 26400),
    80:  (17300, 27200, 45500),
    100: (28900, 45500, 88600),
    125: (44400, 78600, 127500),
    160: (78500, 139600, 226600),
    200: (157600, 248200, 390900),
    224: (194800, 297600, 483400),
    250: (240800, 368000, 616000),
    315: (513000, 716000, 1164000),
    355: (616000, 859000, 1483000),
    400: (859000, 1236000, 2008000),
    500: (1130000, 1670000, 2800000),
    630: (1950000, 2980000, 4840000),
}
_GG_I2T_IN = sorted(_GG_I2T.keys())


def _gg_zeile(nennstrom) -> Optional[tuple]:
    """gG-I²t-Zeile für In. Bei Zwischenwerten (z.B. Diazed 13 A) die nächsthöhere
    Normstufe (konservativ: grösseres Durchlass-I²t = strengere Prüfung). None,
    wenn In über der grössten hinterlegten Stufe (630 A) liegt."""
    try:
        n = float(nennstrom)
    except (TypeError, ValueError):
        return None
    if n <= 0:
        return None
    passend = [i for i in _GG_I2T_IN if i >= n - 1e-9]
    return _GG_I2T[passend[0]] if passend else None


def durchlass_i2t(nennstrom, spannung: float = 400.0) -> Optional[float]:
    """Ausschalt-I²t (Durchlass-/Gesamtintegral) [A²s] einer gG-Sicherung (NH oder
    Diazed) für In. Netze bis 254 V -> 254-V-Spalte, darüber (CH 230/400 V) ->
    440-V-Spalte (konservativ ≥ 400 V). None, wenn nicht hinterlegt."""
    zeile = _gg_zeile(nennstrom)
    if zeile is None:
        return None
    return float(zeile[1] if float(spannung or 0) <= 254 else zeile[2])


def schmelz_i2t(nennstrom) -> Optional[float]:
    """Schmelzintegral (pre-arcing I²t) [A²s] einer gG-Sicherung für In."""
    zeile = _gg_zeile(nennstrom)
    return float(zeile[0]) if zeile is not None else None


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


# Strombegrenzung ("momentaner" Abschmelzbereich): Bezugszeit, ab der eine gG-
# Sicherung als voll strombegrenzend gilt (eine Halbwelle ~10 ms). Übersteigt der
# Kurzschlussstrom i_cl = √(Ausschalt-I²t / T_STROMBEGRENZUNG), liegt der
# Durchlasswert praktisch beim katalogisierten Ausschaltintegral -> Energie-
# vergleich (k·S)² ≥ I²t. Darunter (langsamerer Abschmelzbereich) wird die
# konservative Zeitbetrachtung am Auslöse-Grenzstrom verwendet.
T_STROMBEGRENZUNG_S = 0.01

# Magnetische ("momentane") Auslösung von LS-/Motorschutzschaltern nach
# IEC 60898/60947: oberhalb des magnetischen Ansprechstroms schalten sie innert
# weniger Millisekunden ab. Realistische Ausschaltzeit tief im magnetischen
# Bereich ~5 ms -> Rechenwert T_MAGNETISCH_S. Die konservative Halbwellen-Annahme
# (~10 ms) dient nur dazu, einen Grenzfall zu markieren (Durchlass-I²t der LS wird
# von den Herstellern nur als Kurve, nicht als Zahl veröffentlicht). Ersetzt die
# frühere pauschale 0,1 s, die bei hohem Ik kleine Querschnitte fälschlich
# verwarf, obwohl der LS in Millisekunden abschaltet.
T_MAGNETISCH_S = 0.005
T_MAGNETISCH_KONSERVATIV_S = 0.01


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
    nennstrom: Optional[float] = None,
    spannung: float = 400.0,
) -> Optional[dict]:
    """Thermische Kurzschlussfestigkeit des Leiters, geräteklassen-abhängig.

    Grundkriterium (Energie, NIN 4.3.1 / IEC 60364-4-43): die vom Schutzorgan
    durchgelassene Energie ``I²t`` [A²s] muss kleiner sein als die Kurzschluss-
    festigkeit des Leiters ``(k·S)²`` [A²s] (adiabatische Erwärmung).

    Massgeblicher Durchlasswert je Geräteklasse:

    * **Sicherungen (gG — NH/Diazed):**
      - Strombegrenzender Bereich (``ik_ende ≥ i_cl = √(Ausschalt-I²t/10 ms)``):
        die Durchlassenergie ist praktisch das katalogisierte **Ausschaltintegral**
        (SIBA/IEC 60269-2, :func:`durchlass_i2t`). -> ``(k·S)² ≥ Ausschalt-I²t``.
      - Darunter (langsamer Abschmelzbereich) konservativ die Zeitbetrachtung am
        Auslöse-Grenzstrom: ``I = erforderlich``, ``t = abschaltzeit``.

    * **LS/Motorschutz:** oberhalb des magnetischen Ansprechstroms (``i_momentan``)
      momentane Abschaltung -> ``I = ik_ende``, ``t ≈ 5 ms``. Darunter (nur
      thermisch) konservativ ``t = abschaltzeit``.

    Bestanden, wenn ``(k·S)² >= I²t_durchlass``. Für die Anzeige wird zusätzlich
    eine äquivalente Zeitbetrachtung ``t_zul = (k·S/I)²`` am Bezugsstrom geliefert.
    None, wenn nicht bewertbar (k-Faktor/Strom fehlt).
    """
    k = k_faktor(isolierung, material, querschnitt)
    querschnitt = float(querschnitt or 0)
    if k is None or querschnitt <= 0:
        return None

    e_leiter = (k * querschnitt) ** 2  # Kurzschlussfestigkeit des Leiters [A²s]

    i_ref = None          # Bezugsstrom für die Zeitdarstellung
    e_durchlass = None     # durchgelassene Energie [A²s]
    t_pruef = None
    methode = None
    warnung = None
    durchlasswert = None   # katalogisiertes Ausschalt-I²t (nur Energiemethode)

    if ist_sicherung:
        durchlasswert = durchlass_i2t(nennstrom, spannung)
        # Strombegrenzter (schneller) Bereich -> Energievergleich mit Katalogwert
        if durchlasswert is not None and ik_ende and float(ik_ende) > 0:
            i_cl = (durchlasswert / T_STROMBEGRENZUNG_S) ** 0.5
            if float(ik_ende) >= i_cl:
                i_ref = float(ik_ende)
                e_durchlass = durchlasswert
                t_pruef = e_durchlass / (i_ref ** 2)
                methode = "sicherung_energie"
        # Langsamer Abschmelzbereich -> konservative Zeitbetrachtung am Grenzstrom
        if methode is None:
            if erforderlich:
                i_ref = float(erforderlich)
                t_pruef = float(abschaltzeit or 0)
                e_durchlass = i_ref ** 2 * t_pruef
                methode = "sicherung_zeit"
            elif durchlasswert is not None and ik_ende and float(ik_ende) > 0:
                # kein Grenzstrom (Kombination nicht in Auslöse-Tabelle), aber
                # Katalog-I²t vorhanden -> Energievergleich als Rückfall
                i_ref = float(ik_ende)
                e_durchlass = durchlasswert
                t_pruef = e_durchlass / (i_ref ** 2)
                methode = "sicherung_energie"
            else:
                return None
    else:
        if not ik_ende:
            return None
        i_ref = float(ik_ende)
        if i_momentan and float(ik_ende) >= float(i_momentan):
            t_pruef = T_MAGNETISCH_S
            methode = "ls_magnetisch"
        else:
            t_pruef = float(abschaltzeit or 0)
            methode = "ls_thermisch"
        e_durchlass = i_ref ** 2 * t_pruef

    if not e_durchlass or e_durchlass <= 0 or not i_ref or i_ref <= 0:
        return None

    bestanden = e_leiter >= e_durchlass
    t_zulaessig = e_leiter / (i_ref ** 2)

    # Grenzfall im magnetischen LS-Bereich: besteht bei realistischer Moment-
    # auslösung (~5 ms), nicht aber bei konservativer Halbwellen-Annahme (~10 ms).
    if methode == "ls_magnetisch" and bestanden and t_zulaessig < T_MAGNETISCH_KONSERVATIV_S:
        warnung = (
            "Grenzfall: besteht bei realistischer Momentauslösung (~5 ms), nicht "
            "aber bei konservativer Halbwellen-Annahme (~10 ms). Für Gewissheit den "
            "Hersteller-Durchlasswert (I²t bzw. Durchlassstrom) des LS heranziehen."
        )
    elif methode == "ls_magnetisch" and not bestanden:
        warnung = (
            "Mit realistischen ~5 ms gerechnet. Strombegrenzende LS/Motorschutz"
            "schalter begrenzen die Durchlassenergie stark — für den Grenzfall den "
            "Hersteller-Durchlasswert (I²t) heranziehen."
        )

    ergebnis = {
        "k": k,
        "methode": methode,
        "i_pruef": round(i_ref, 0),
        "t_pruef": round(t_pruef, 4),
        "t_zulaessig": round(t_zulaessig, 3),
        "e_leiter": round(e_leiter, 0),
        "e_durchlass": round(e_durchlass, 0),
        "durchlass_i2t": round(durchlasswert, 0) if durchlasswert is not None else None,
        "spannung": spannung,
        # Rückwärtskompatibel: ältere Views lasen "abschaltzeit"
        "abschaltzeit": round(t_pruef, 4),
        "bestanden": bestanden,
    }
    if warnung:
        ergebnis["warnung"] = warnung
    return ergebnis
