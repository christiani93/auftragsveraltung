"""NIN SN 411000:2025, Kap. 5.2.1 Tabelle 5 — Aufbau und Anwendung
ortsfest verlegter Leiter (fest verlegte Installations-/Energiekabel und
Aderleitungen).

Gegenstück zu :mod:`models.leitertypen_tabelle` (Tab. 6, ortsveränderliche
Leiter aus Litzen). Reine Nachschlage-Referenz, um aus der Leitungsbezeichnung
bzw. einem aufgedruckten Bauartkurzzeichen (Cenelec/harmonisiert und CH/SEV) die
Nennspannung und die max. Betriebstemperatur am Leiter abzulesen — und daraus
grob die Isolierstoff-Klasse (PVC 70 °C / vernetzt VPE-EPR 90 °C) für die
Belastbarkeits-Tabellen der Querschnitt-/Leitungs-Rechner zu übernehmen.

Massgeblich für die Isolierung ist die Spalte "Max. Temperatur am Leiter, im
Betrieb": 70 °C -> PVC, 90 °C -> vernetzt (VPE/EPR). Werte > 100 °C (z.B.
Photovoltaik-Kabel 120 °C) passen zu keiner der beiden Standard-Tabellen -> dann
die Belastbarkeit direkt in der NIN prüfen.

HINWEIS zur Quelle: die Bauartkurzzeichen wurden aus der (fotografierten)
gedruckten Tabelle übernommen. Nennspannung und Betriebstemperatur — die hier
relevanten Felder — sind eindeutig; einzelne Kurzzeichen bitte bei Zweifel gegen
die NIN gegenprüfen. Die ebenfalls in Tab. 5 enthaltenen Spalten Brandklasse,
Verlegeart und Umgebungs-Einflüsse sind hier bewusst NICHT abgebildet, um keine
unsicheren Werte in sicherheitsrelevante Felder zu übernehmen.
"""
from __future__ import annotations

from models.leitertypen_tabelle import isolierung_fuer_temp

# Felder wie in Tab. 6: name, cenelec (harmonisiert/Cenelec), sev (CH-Kurzzeichen),
# u (U0/U [V]), max_temp_betrieb [°C am Leiter im Betrieb].
LEITERTYPEN_ORTSFEST = [
    # --- PVC-isoliert (70 °C -> PVC) ------------------------------------------
    {"name": "PVC-Aderleitung", "cenelec": "H07V-U / H07V-R", "sev": "T-Draht / T-Seil", "u": "450/750", "max_temp_betrieb": 70},
    {"name": "PVC-Verdrahtungsleitung", "cenelec": "H07V-K", "sev": "T-Litze", "u": "450/750", "max_temp_betrieb": 70},
    {"name": "PVC-Verdrahtungsleitung (kältebeständig)", "cenelec": "H07V3-K", "sev": "T-Litze", "u": "450/750", "max_temp_betrieb": 70},
    {"name": "PVC-Installationskabel / PVC-Energieverteilungskabel", "cenelec": "CH-N1VV-U / CH-N1VV-R", "sev": "Tdc / TT", "u": "600/1000", "max_temp_betrieb": 70},
    {"name": "Abgeschirmte PVC-Schlauchleitung (fest verlegt)", "cenelec": "CH-N05VC5V-F / CH-N05VVC7-F / CH-N05VV8V-F", "sev": "", "u": "300/500", "max_temp_betrieb": 70},
    {"name": "Stahlbandarmiertes PVC-Energieverteilungskabel", "cenelec": "", "sev": "TT-CLT / Tdc-aT", "u": "600/1000", "max_temp_betrieb": 70},
    {"name": "Installationskabel", "cenelec": "", "sev": "FE0D", "u": "600/1000", "max_temp_betrieb": 70},
    {"name": "Stahlbandarmiertes Installationskabel", "cenelec": "", "sev": "FE0D-CL", "u": "600/1000", "max_temp_betrieb": 70},
    {"name": "Stahlbandarmiertes Installationskabel mit hohem Brandschutz", "cenelec": "", "sev": "FE0fiC-CL", "u": "600/1000", "max_temp_betrieb": 70},
    {"name": "Stahlbandarmiertes Installationskabel mit sehr hohem Brandschutz", "cenelec": "", "sev": "FE0B2-CL", "u": "600/1000", "max_temp_betrieb": 70},

    # --- Vernetzt / 90 °C -> VPE/EPR ------------------------------------------
    {"name": "Installationskabel mit hohem Brandschutz", "cenelec": "", "sev": "FE0fiC", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Installationskabel mit sehr hohem Brandschutz", "cenelec": "", "sev": "FE0B2", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Aderleitung vernetzt halogenfrei", "cenelec": "H07Z-U / H07Z-R", "sev": "", "u": "450/750", "max_temp_betrieb": 90},
    {"name": "Aderleitung vernetzt halogenfrei (flexibel)", "cenelec": "H07Z-K", "sev": "", "u": "450/750", "max_temp_betrieb": 90},
    {"name": "Energiekabel mit Funktionserhalt", "cenelec": "(N)HXH E30-E90", "sev": "", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Energieverteilungskabel", "cenelec": "GKT/GKN · XKT/XKN", "sev": "", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Energieverteilungskabel", "cenelec": "GMN / NAT", "sev": "", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Installationskabel halogenfrei", "cenelec": "", "sev": "FE5 / FE5-Seil", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Installationskabel mit Isolationserhalt FE180", "cenelec": "", "sev": "FE180 / FE180-Seil", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "PVC-Verdrahtungsleitung erhöht wärmebeständig", "cenelec": "CH-N05V2-K", "sev": "Tv", "u": "300/500", "max_temp_betrieb": 90},

    # --- Spezial (> 100 °C, keine PVC/VPE-Standard-Zuordnung) ------------------
    {"name": "Photovoltaik-Kabel (Standard)", "cenelec": "H1Z2Z2-K", "sev": "", "u": "1500 DC", "max_temp_betrieb": 120},
    {"name": "Photovoltaik-Kabel (erhöhte Wasserbeständigkeit)", "cenelec": "", "sev": "Solar W/R", "u": "1500 DC", "max_temp_betrieb": 120},
]


def kurz_bezeichnung(eintrag: dict) -> str:
    """Kompaktes Kurzzeichen zum Voranstellen vor das Kabel-Format
    (z.B. 'TT' -> 'TT 3x2.5mm²').

    Reihenfolge: zuerst das CH/SEV-Kurzzeichen (in der Praxis handgeschrieben,
    z.B. T-Draht, TT, Tdc), sonst das harmonisierte Cenelec-Zeichen
    (z.B. H07V-U, CH-N1VV-U). Bei Mehrfach-Angaben ('Tdc / TT') nur die erste
    Variante. Fällt auf den Klartext-Namen zurück, wenn kein Kurzzeichen da ist.
    """
    for feld in ("sev", "cenelec"):
        wert = (eintrag.get(feld) or "").strip()
        if wert:
            # "Tdc / TT" bzw. "H07V-U / H07V-R" -> erste Variante
            return wert.split("/")[0].split("·")[0].strip()
    return (eintrag.get("name") or "").strip()


def leitertypen_ortsfest_json() -> list[dict]:
    """Tab.-5-Zeilen inkl. abgeleiteter Isolierstoff-Klasse ('pvc'/'vpe'/None)
    und kompaktem Kurzzeichen ('kurz') zum Voranstellen vor das Kabel-Format."""
    return [
        {
            **t,
            "isolierung": isolierung_fuer_temp(t["max_temp_betrieb"]),
            "kurz": kurz_bezeichnung(t),
        }
        for t in LEITERTYPEN_ORTSFEST
    ]
