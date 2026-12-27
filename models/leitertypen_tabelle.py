"""NIN SN 411000:2025, Kap. 5.2.1 Tabelle 6 — Aufbau und Anwendung
ortsveränderlich verlegter Leiter aus Litzen (Schlauch-/Gummileitungen,
Anschlussschnüre).

Reine Nachschlage-Referenz, um ein auf dem Kabelmantel aufgedrucktes
Bauartkurzzeichen (SEV ist in der Praxis gebräuchlicher als die Cenelec-
Bezeichnung) einer Leitungsbezeichnung + max. Betriebstemperatur am Leiter
zuzuordnen. NICHT Teil der Belastbarkeits-Tabellen (Tab. 4-7) für fest
verlegte Leitungen, die Querschnitt-/Leitungs-Rechner verwenden — ortsver-
änderliche Leitungen (Schnüre, Schlauchleitungen) fallen nicht unter diese
Tabellen. Die Max.-Temperatur "im Betrieb" dient hier nur als grobe
Orientierung, welcher Isolierstoff-Klasse (PVC 70 °C / VPE-EPR 90 °C) eine
Leitung am ehesten entspricht.
"""
from __future__ import annotations

from typing import Optional

LEITERTYPEN = [
    {"name": "Umflochtene Gummi-Verdrahtungsleitung", "cenelec": "CH-N05RT-F / CH-N05RT6-F", "sev": "GFB / GFS", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Umflochtene und verseilte Gummiaderschnur", "cenelec": "CH-N05RT6-F", "sev": "GtB / GtS", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "PVC-Schlauchleitung, runde Ausführung", "cenelec": "CH-N05W-F", "sev": "Td", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Leichte PVC-Schlauchleitung, runde Ausführung", "cenelec": "CH-N03W-F", "sev": "Tdlr", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Schlauchleitung mit Polyurethanmantel", "cenelec": "CH-N05VQ-F / CH-N05VQQ-F", "sev": "PUR-PUR", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Schwere Schlauchleitung mit Polyurethanmantel", "cenelec": "CH-N07VQ-F / CH-N0700-F", "sev": "PUR-PUR", "u": "450/750", "max_temp_betrieb": 60},
    {"name": "Schwere Schlauchleitung mit Polyurethanmantel", "cenelec": "H07BQ-F", "sev": "", "u": "450/750", "max_temp_betrieb": 90},
    {"name": "Schwere Schlauchleitung mit Polyurethanmantel", "cenelec": "", "sev": "EPR-PUR", "u": "600/1000", "max_temp_betrieb": 90},
    {"name": "Verstärkte PVC-Schlauchleitung", "cenelec": "CH-N1VTV-F", "sev": "Tdv", "u": "600/1000", "max_temp_betrieb": 60},
    {"name": "Schlauchleitung mit Polychloroprenmantel", "cenelec": "H05RN-F / CH-N05RN-F", "sev": "Gd", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Schlauchleitung mit Polychloroprenmantel", "cenelec": "H07RN-F", "sev": "", "u": "450/750", "max_temp_betrieb": 60},
    {"name": "Wasserbeständige Schlauchleitung mit Polychloroprenmantel", "cenelec": "H07RN8-F", "sev": "", "u": "450/750", "max_temp_betrieb": 60},
    {"name": "Schlauchleitung mit Gummimantel", "cenelec": "H05RR-F / CH-N05RR-F", "sev": "Gd", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Gummiaderschnur", "cenelec": "H03RT-F", "sev": "GrB", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Verstärkte Gummi-Schlauchleitung", "cenelec": "CH-N1RTR-F / CH-NRTN-F", "sev": "Gdv", "u": "600/1000", "max_temp_betrieb": 60},
    {"name": "PVC-Schlauchleitung", "cenelec": "H05W-F", "sev": "Td", "u": "300/500", "max_temp_betrieb": 60},
    {"name": "Leichte PVC-Schlauchleitung", "cenelec": "H03W-F / H03WH2-F", "sev": "Tdlr / Tdlf", "u": "300/300", "max_temp_betrieb": 60},
    {"name": "Leichte Zwillingsleitung", "cenelec": "H03Vh-Y(-H)", "sev": "Tlf", "u": "300/300", "max_temp_betrieb": 40},
    {"name": "Erhöht wärmebeständige Silikon-Gummiaderleitung", "cenelec": "H05SJ-5", "sev": "Gw", "u": "300/500", "max_temp_betrieb": 180},
]


def isolierung_fuer_temp(max_temp_betrieb: Optional[float]) -> Optional[str]:
    """Grobe Zuordnung Max.-Betriebstemperatur -> Isolierstoff-Klasse des
    Querschnitt-/Leitungs-Rechners ('pvc' 70 °C / 'vpe' 90 °C). None, wenn die
    Temperatur zu keiner der beiden eindeutig passt (z.B. 40 °C oder 180 °C
    Spezial-Isolierungen) — dann bitte die Belastbarkeit direkt in der NIN
    prüfen statt eine der beiden Tabellen anzunähern."""
    if max_temp_betrieb is None:
        return None
    if 60 <= max_temp_betrieb <= 70:
        return "pvc"
    if 85 <= max_temp_betrieb <= 100:
        return "vpe"
    return None


def leitertypen_json() -> list[dict]:
    return [{**t, "isolierung": isolierung_fuer_temp(t["max_temp_betrieb"])} for t in LEITERTYPEN]
