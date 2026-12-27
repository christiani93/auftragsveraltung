"""NIN SN 411000:2025, 5.2.3 Tabelle 3 — "Verlegearten".

Ordnet einer konkreten Installationssituation (Kennzahl KZ) die Referenz-Verlegeart
(A1/A2/B1/B2/C/D/E/F/G) zur Ermittlung der Strombelastbarkeit zu (vgl. 5.2.3 Tab. 2).
Damit kann im Querschnitt-Rechner / Leitungs-Check die Verlegeart aus der Situation
bestimmt werden, statt sie aus dem Kopf zu wählen.

Spalte "Referenz-Verlegeart" der Tabelle 3 ist hier als ``art`` abgebildet:
  * fester Schlüssel  "A1".."G"  -> eindeutige Referenz-Verlegeart
  * "E_F"                        -> E (mehradriges Kabel) ODER F (einadrige Kabel)
  * "hohlraum"                   -> hängt vom Verhältnis Hohlraumtiefe V / Kabel- bzw.
                                    Rohr-Aussendurchmesser De ab (siehe ``schwellen``)
  * None                         -> in der Norm "(in Bearbeitung)", keine Zuordnung

``schwellen`` (nur bei art == "hohlraum"): Liste (v_min_faktor, v_max_faktor, art),
Grenzen als Vielfaches von De; v_max_faktor None = nach oben offen.
"""
from __future__ import annotations

from typing import Optional

# Gruppen für die UI-Gliederung (Reihenfolge = Anzeige-Reihenfolge).
GRUPPEN = {
    "wand": "In / auf Wänden & Decken",
    "kanal": "Installationskanäle, Leisten, Unterflur",
    "rahmen": "Rohre in Rahmen / Formleisten",
    "luft": "Frei in Luft, Kabelwanne / -leiter",
    "hohlraum": "Gebäude- / Deckenhohlräume (abhängig von V/De)",
    "erdreich": "Im Erdreich / Wasser",
}


class _S:
    """Ein Tabellen-3-Eintrag."""
    __slots__ = ("kz", "gruppe", "text", "art", "schwellen", "hinweis")

    def __init__(self, kz, gruppe, text, art, schwellen=None, hinweis=""):
        self.kz = kz
        self.gruppe = gruppe
        self.text = text
        self.art = art
        self.schwellen = schwellen
        self.hinweis = hinweis


# Schwellen für die Hohlraum-Fälle (V = Hohlraumtiefe, De = Aussendurchmesser).
_H_5_50 = [(1.5, 5, "B2"), (5, 50, "B1")]       # KZ 40, 47
_H_20 = [(1.5, 20, "B2"), (20, None, "B1")]      # KZ 41, 43, 45, 54

# Komplette Tabelle 3 (KZ 1..80; "(in Bearbeitung)"-Zeilen mit art=None).
TAB3 = [
    _S(1, "wand", "Aderleitungen / einadrige Kabel im Elektro-Installationsrohr in einer wärmegedämmten Wand", "A1"),
    _S(2, "wand", "Mehradriges Kabel im Elektro-Installationsrohr in einer wärmegedämmten Wand", "A2"),
    _S(3, "wand", "Mehradriges Kabel direkt in einer wärmegedämmten Wand", "A1"),
    _S(4, "wand", "Aderleitungen / einadrige Kabel im Elektro-Installationsrohr auf Holzwand oder Mauerwerk (Abstand < 0,3× Rohr-Ø)", "B1"),
    _S(5, "wand", "Mehradriges Kabel im Elektro-Installationsrohr auf Holzwand oder Mauerwerk (Abstand < 0,3× Rohr-Ø)", "B2"),
    _S(6, "kanal", "Aderleitungen / einadrige Kabel im geschlossenen Installationskanal auf Holzwand/Mauerwerk — horizontaler Verlauf", "B1"),
    _S(7, "kanal", "Aderleitungen / einadrige Kabel im geschlossenen Installationskanal auf Holzwand/Mauerwerk — vertikaler Verlauf", "B1"),
    _S(8, "kanal", "Mehradrige Kabel im geschlossenen Installationskanal auf Holzwand/Mauerwerk — horizontaler Verlauf", "B2",
       hinweis="Norm: in Bearbeitung; Werte für Verlegeart B2 dürfen verwendet werden."),
    _S(9, "kanal", "Mehradrige Kabel im geschlossenen Installationskanal auf Holzwand/Mauerwerk — vertikaler Verlauf", "B2",
       hinweis="Norm: in Bearbeitung; Werte für Verlegeart B2 dürfen verwendet werden."),
    _S(10, "kanal", "Aderleitungen / einadrige Kabel in einem heruntergehängten Installationskanal", "B1"),
    _S(11, "kanal", "Mehradrige Kabel in einem heruntergehängten Installationskanal", "B2"),
    _S(12, "rahmen", "Aderleitungen / einadrige Kabel in Formleisten / -teilen", "A1"),
    _S(13, "kanal", "Aderleitungen / einadrige Kabel in einem Sockelleistenkanal", "B1"),
    _S(14, "kanal", "Mehradrige Kabel in einem Sockelleistenkanal", "B2"),
    _S(15, "rahmen", "Aderleitungen im Installationsrohr oder ein-/mehradrige Kabel in Türrahmen", "A1"),
    _S(16, "rahmen", "Aderleitungen im Installationsrohr oder ein-/mehradrige Kabel in Fensterrahmen", "A1"),
    _S(20, "wand", "Ein-/mehradriges Kabel auf Holzwand oder Mauerwerk (Abstand < 0,3× Kabel-Ø)", "C"),
    _S(21, "wand", "Ein-/mehradriges Kabel direkt auf einer Holz- oder Betondecke installiert", "C",
       hinweis="Häufung nach 5.2.3 Tab. 21 Zeile 3."),
    _S(22, "wand", "Ein-/mehradriges Kabel mit Distanz von einer Decke", None),
    _S(23, "luft", "Feste Installation von heruntergehängten Betriebsmitteln", "C",
       hinweis="Häufung nach 5.2.3 Tab. 21 Zeile 3."),
    _S(30, "luft", "Ein-/mehradrige Kabel auf nicht gelochter Kabelwanne, horizontal oder vertikal", "C",
       hinweis="Häufung nach 5.2.3 Tab. 21 Zeile 2."),
    _S(31, "luft", "Ein-/mehradrige Kabel auf gelochter Kabelwanne, horizontal oder vertikal", "E_F"),
    _S(32, "luft", "Ein-/mehradrige Kabel auf Kabelkonsolen oder Gitterkanälen, horizontal oder vertikal", "E_F"),
    _S(33, "luft", "Ein-/mehradrige Kabel mit Abstand > 0,3× Kabel-Ø von einer Wand", "E_F"),
    _S(34, "luft", "Ein-/mehradrige Kabel auf Kabelleiter", "E_F"),
    _S(35, "luft", "Ein-/mehradrige Kabel aufgehängt an einem Tragseil oder mit eingebautem Tragseil", "E_F"),
    _S(36, "luft", "Blanke Leiter oder Aderleitungen auf Isolatoren", "G"),
    _S(40, "hohlraum", "Ein-/mehradrige Kabel in einem Gebäudehohlraum", "hohlraum", schwellen=_H_5_50),
    _S(41, "hohlraum", "Aderleitungen im Installationsrohr in einem Gebäudehohlraum", "hohlraum", schwellen=_H_20),
    _S(42, "hohlraum", "Ein-/mehradriges Kabel im Installationsrohr in einem Gebäudehohlraum", None),
    _S(43, "hohlraum", "Aderleitungen im geschlossenen Installationskanal in einem Gebäudehohlraum", "hohlraum", schwellen=_H_20),
    _S(44, "hohlraum", "Ein-/mehradriges Kabel im geschlossenen Installationskanal in einem Gebäudehohlraum", None),
    _S(45, "hohlraum", "Aderleitungen im geschlossenen Installationskanal im Mauerwerk (spez. Wärmewiderstand ≤ 2 K·m/W)", "hohlraum", schwellen=_H_20),
    _S(46, "hohlraum", "Ein-/mehradriges Kabel im geschlossenen Installationskanal im Mauerwerk (spez. Wärmewiderstand ≤ 2 K·m/W)", None),
    _S(47, "hohlraum", "Ein-/mehradriges Kabel im Deckenhohlraum / im Hohlboden", "hohlraum", schwellen=_H_5_50),
    _S(50, "kanal", "Aderleitungen / einadrige Kabel in einem Installationskanal für Unterflurverlegung", "B1"),
    _S(51, "kanal", "Mehradrige Kabel in einem Installationskanal für Unterflurverlegung", "B2"),
    _S(52, "kanal", "Aderleitungen / einadrige Kabel in einem bündig eingelassenen Installationskanal", "B1"),
    _S(53, "kanal", "Mehradrige Kabel in einem bündig eingelassenen Installationskanal", "B2"),
    _S(54, "kanal", "Aderleitungen / einadrige Kabel im Installationsrohr in einem unbelüfteten Kabelkanal, horizontal oder vertikal", "hohlraum", schwellen=_H_20),
    _S(55, "kanal", "Aderleitungen im Installationsrohr in einem offenen oder belüfteten Kabelkanal im Fussboden", "B1"),
    _S(56, "kanal", "Ein-/mehradriges Kabel in einem offenen oder belüfteten Kabelkanal, horizontal oder vertikal", "B1"),
    _S(57, "wand", "Ein-/mehradriges Kabel direkt im Mauerwerk (spez. Wärmewiderstand ≤ 2 K·m/W), ohne zusätzlichen mechanischen Schutz, zum Einmauern geeignet", "C"),
    _S(58, "wand", "Ein-/mehradriges Kabel direkt im Mauerwerk (spez. Wärmewiderstand ≤ 2 K·m/W), mit zusätzlichem mechanischem Schutz, zum Einmauern geeignet", "C"),
    _S(59, "wand", "Aderleitungen / einadrige Kabel im Installationsrohr im Mauerwerk", "B1"),
    _S(60, "wand", "Mehradriges Kabel im Installationsrohr im Mauerwerk", "B2"),
    _S(70, "erdreich", "Mehradrige Kabel in einem Kabelschutzrohr oder -kanal im Erdreich verlegt", "D"),
    _S(71, "erdreich", "Einadrige Kabel in einem Kabelschutzrohr oder -kanal im Erdreich verlegt", "D"),
    _S(72, "erdreich", "Ein-/mehradrige Kabel mit Schutzmantel direkt im Erdreich verlegt, ohne zusätzlichen mechanischen Schutz", "D"),
    _S(73, "erdreich", "Ein-/mehradrige Kabel mit Schutzmantel direkt im Erdreich verlegt, mit zusätzlichem mechanischem Schutz", "D"),
    _S(80, "erdreich", "Ein-/mehradrige Kabel mit Schutzmantel im Wasser verlegt", None),
]

_BY_KZ = {str(s.kz): s for s in TAB3}


def hohlraum_verlegeart(schwellen, v_de: float) -> Optional[str]:
    """Verlegeart (B1/B2) aus dem Verhältnis V/De für einen Hohlraum-Fall.
    None, wenn das Verhältnis ausserhalb aller Schwellen liegt."""
    try:
        r = float(v_de)
    except (TypeError, ValueError):
        return None
    for v_min, v_max, art in schwellen:
        if r >= v_min and (v_max is None or r < v_max):
            return art
    return None


def bestimme_verlegeart(kz, v_de: Optional[float] = None, mehradrig: bool = True) -> dict:
    """Referenz-Verlegeart zu einer Kennzahl KZ.

    Gibt ein Dict mit ``verlegeart`` (Schlüssel für die Rechner, oder None), einer
    ``auswahl``-Liste (bei E/F die beiden Optionen) und einem ``hinweis`` zurück.
    """
    s = _BY_KZ.get(str(kz))
    if s is None:
        return {"verlegeart": None, "hinweis": "Kennzahl nicht gefunden.", "auswahl": []}

    hinweis = s.hinweis
    if s.art is None:
        return {"kz": s.kz, "text": s.text, "verlegeart": None, "auswahl": [],
                "hinweis": (hinweis + " " if hinweis else "") + "In der Norm noch in Bearbeitung — keine Referenz-Verlegeart."}

    if s.art == "E_F":
        gewaehlt = "E" if mehradrig else "F"
        return {"kz": s.kz, "text": s.text, "verlegeart": gewaehlt,
                "auswahl": [("E", "E — mehradriges Kabel"), ("F", "F — einadrige Kabel")],
                "hinweis": (hinweis + " " if hinweis else "") + "E für mehradrige Kabel, F für einadrige Kabel."}

    if s.art == "hohlraum":
        va = hohlraum_verlegeart(s.schwellen, v_de) if v_de is not None else None
        bed = "; ".join(
            ("{}×De ≤ V < {}×De → {}".format(a, b, art) if b is not None else "V ≥ {}×De → {}".format(a, art))
            for a, b, art in s.schwellen
        )
        h = "Abhängig vom Verhältnis Hohlraumtiefe V zu Aussendurchmesser De: " + bed + "."
        return {"kz": s.kz, "text": s.text, "verlegeart": va, "auswahl": [],
                "hinweis": (hinweis + " " if hinweis else "") + h}

    return {"kz": s.kz, "text": s.text, "verlegeart": s.art, "auswahl": [], "hinweis": hinweis}


def tab3_json() -> list:
    """Alle Einträge als serialisierbare Dicts (für das Frontend-Widget)."""
    out = []
    for s in TAB3:
        out.append({
            "kz": s.kz,
            "gruppe": s.gruppe,
            "text": s.text,
            "art": s.art,
            "schwellen": [[a, b, art] for a, b, art in s.schwellen] if s.schwellen else None,
            "hinweis": s.hinweis or "",
        })
    return out


def gruppierte_liste() -> list:
    """Situationen nach Gruppe für die UI: [(gruppe_key, label, [eintrag, ...]), ...]."""
    out = []
    for key, label in GRUPPEN.items():
        eintraege = []
        for s in TAB3:
            if s.gruppe != key:
                continue
            detail = s.hinweis or ""
            if s.art is None:
                ref = "in Bearbeitung"
            elif s.art == "E_F":
                ref = "E oder F"
                detail = (detail + " " if detail else "") + "E = mehradriges Kabel, F = einadrige Kabel."
            elif s.art == "hohlraum":
                ref = "B1 / B2"
                bed = "; ".join(
                    ("{}×De ≤ V < {}×De → {}".format(a, b, art) if b is not None
                     else "V ≥ {}×De → {}".format(a, art))
                    for a, b, art in s.schwellen
                )
                detail = (detail + " " if detail else "") + bed + "."
            else:
                ref = s.art
            eintraege.append({
                "kz": s.kz,
                "text": s.text,
                "ref": ref,
                "art": s.art,
                "detail": detail,
            })
        if eintraege:
            out.append((key, label, eintraege))
    return out
