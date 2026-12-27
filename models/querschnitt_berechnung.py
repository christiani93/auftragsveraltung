"""Leiterquerschnitt-Bestimmung nach NIN SN 411000:2025 (Kap. 5.2.3 Strombelastbarkeit).

Bestimmt den kleinsten zulässigen Querschnitt, damit die korrigierte
Strombelastbarkeit Iz = I_Tabelle · f_Temperatur · f_Häufung mindestens dem
Bemessungsstrom des Schutzorgans (In) entspricht.

Enthaltene Tabellen (v1 — Gebäudeinstallation):
  * Belastbarkeit: 5.2.3 Tabelle 4 (PVC, 2 Leiter, 70°C),
    Tabelle 5 (VPE/EPR, 2 Leiter, 90°C), Tabelle 6 (PVC, 3 Leiter, 70°C),
    Tabelle 7 (VPE/EPR, 3 Leiter, 90°C). Spalten Verlegeart A1/A2/B1/B2/C/D.
  * Umgebungstemperatur Luft: 5.2.3 Tabelle 18.
  * Bodentemperatur (Verlegeart D): 5.2.3 Tabelle 19.
  * Häufung (gebündelt): 5.2.3 Tabelle 21, Zeile 1.

NICHT enthalten (v2): Verlegearten E/F/G (einadrig frei in Luft, Tab. 10–15),
mineralisolierte Kabel (Tab. 8/9), Erdboden-Häufung/Wärmeleitfähigkeit (Tab. 20/22/23).
"""
from __future__ import annotations

from typing import Optional

# Verlegeart -> Spaltenindex in den Belastbarkeits-Tupeln (A1,A2,B1,B2,C,D)
VERLEGEARTEN = ["A1", "A2", "B1", "B2", "C", "D"]
_VA_INDEX = {va: i for i, va in enumerate(VERLEGEARTEN)}

VERLEGEART_LABEL = {
    "A1": "A1 – Aderleitungen im Rohr in wärmegedämmter Wand",
    "A2": "A2 – Mehradriges Kabel im Rohr in wärmegedämmter Wand",
    "B1": "B1 – Aderleitungen im Rohr auf Wand / Holz",
    "B2": "B2 – Mehradriges Kabel im Rohr auf Wand / Holz",
    "C":  "C – Kabel direkt auf Wand / Holz",
    "D":  "D – Kabel im Rohr im Erdreich",
    "E":  "E – Mehradriges Kabel frei in Luft",
    "F":  "F – Einadrige Kabel mit Berührung, frei in Luft",
    "F_eben": "F – Einadrig, 3 Leiter eben nebeneinander (Berührung)",
    "G_h": "G – Einadrig, 3 Leiter eben mit Abstand (horizontal)",
    "G_v": "G – Einadrig, 3 Leiter eben mit Abstand (vertikal)",
}

# Reihenfolge für die Auswahl in der UI
VERLEGEART_OPTIONEN = ["A1", "A2", "B1", "B2", "C", "D", "E", "F", "F_eben", "G_h", "G_v"]

# Bei diesen Verlegearten ist die Leiterzahl fix 3 (bauartbedingt).
VERLEGEART_NUR_3L = {"F_eben", "G_h", "G_v"}

ISOLIERUNGEN = {"pvc": "PVC (70 °C)", "vpe": "VPE/EPR (90 °C)"}
MATERIALIEN = {"cu": "Kupfer", "al": "Aluminium"}

# --- Strombelastbarkeit [A] je Querschnitt [mm²] --------------------------------
# Tupel-Reihenfolge je Zeile: (A1, A2, B1, B2, C, D)

# 5.2.3 Tabelle 4 — PVC, 2 belastete Leiter, Cu/Al, 70 °C / 30 °C Luft / 20 °C Erde
_T4 = {
    "cu": {
        1.5: (14.5, 14, 17.5, 16.5, 19.5, 22),
        2.5: (19.5, 18.5, 24, 23, 27, 29),
        4: (26, 25, 32, 30, 36, 37),
        6: (34, 32, 41, 38, 46, 46),
        10: (46, 43, 57, 52, 63, 60),
        16: (61, 57, 76, 69, 85, 78),
        25: (80, 75, 101, 90, 112, 99),
        35: (99, 92, 125, 111, 138, 119),
        50: (119, 110, 151, 133, 168, 140),
        70: (151, 139, 192, 168, 213, 173),
        95: (182, 167, 232, 201, 258, 204),
        120: (210, 192, 269, 232, 299, 231),
        150: (240, 219, 300, 258, 344, 261),
        185: (273, 248, 341, 294, 392, 292),
        240: (321, 291, 400, 344, 461, 336),
        300: (367, 334, 458, 394, 530, 379),
    },
    "al": {
        2.5: (15, 14.5, 18.5, 17.5, 21, 22),
        4: (20, 19.5, 25, 24, 28, 29),
        6: (26, 25, 32, 30, 36, 36),
        10: (36, 33, 44, 41, 49, 47),
        16: (48, 44, 60, 54, 66, 61),
        25: (63, 58, 79, 71, 83, 77),
        35: (77, 71, 97, 86, 103, 93),
        50: (93, 86, 118, 104, 125, 109),
        70: (118, 108, 150, 131, 160, 135),
        95: (142, 130, 181, 157, 195, 159),
        120: (164, 150, 210, 181, 226, 180),
        150: (189, 172, 234, 201, 261, 204),
        185: (215, 195, 266, 230, 298, 228),
        240: (252, 229, 312, 269, 352, 262),
        300: (289, 263, 358, 308, 406, 296),
    },
}

# 5.2.3 Tabelle 5 — VPE/EPR, 2 belastete Leiter, Cu/Al, 90 °C
_T5 = {
    "cu": {
        1.5: (19, 18.5, 23, 22, 24, 25),
        2.5: (26, 25, 31, 30, 33, 33),
        4: (35, 33, 42, 40, 45, 43),
        6: (45, 42, 54, 51, 58, 53),
        10: (61, 57, 75, 69, 80, 71),
        16: (81, 76, 100, 91, 107, 91),
        25: (106, 99, 133, 119, 138, 116),
        35: (131, 121, 164, 146, 171, 139),
        50: (158, 145, 198, 175, 209, 164),
        70: (200, 183, 253, 221, 269, 203),
        95: (241, 220, 306, 265, 328, 239),
        120: (278, 253, 354, 305, 382, 271),
        150: (318, 290, 393, 334, 441, 306),
        185: (362, 329, 449, 384, 506, 343),
        240: (424, 386, 528, 459, 599, 395),
        300: (486, 442, 603, 532, 693, 446),
    },
    "al": {
        2.5: (20, 19.5, 25, 23, 26, 26),
        4: (27, 26, 33, 31, 35, 33),
        6: (35, 33, 43, 40, 45, 42),
        10: (48, 45, 59, 54, 62, 55),
        16: (64, 60, 79, 72, 84, 71),
        25: (84, 78, 105, 94, 101, 90),
        35: (103, 96, 130, 115, 126, 108),
        50: (125, 115, 157, 138, 154, 128),
        70: (158, 145, 200, 175, 198, 158),
        95: (191, 175, 242, 210, 241, 186),
        120: (220, 201, 281, 242, 280, 211),
        150: (253, 230, 307, 261, 324, 238),
        185: (288, 262, 351, 300, 371, 267),
        240: (339, 307, 412, 358, 439, 307),
        300: (387, 352, 471, 415, 508, 345),
    },
}

# 5.2.3 Tabelle 6 — PVC, 3 belastete Leiter, Cu/Al, 70 °C
_T6 = {
    "cu": {
        1.5: (13.5, 13, 15.5, 15, 17.5, 18),
        2.5: (18, 17.5, 21, 20, 24, 24),
        4: (24, 23, 28, 27, 32, 30),
        6: (31, 29, 36, 34, 41, 38),
        10: (42, 39, 50, 46, 57, 50),
        16: (56, 52, 68, 62, 76, 64),
        25: (73, 68, 89, 80, 96, 82),
        35: (89, 83, 110, 99, 119, 98),
        50: (108, 99, 134, 118, 144, 116),
        70: (136, 125, 171, 149, 184, 143),
        95: (164, 150, 207, 179, 223, 169),
        120: (188, 172, 239, 206, 259, 192),
        150: (216, 196, 262, 225, 299, 217),
        185: (245, 223, 296, 255, 341, 243),
        240: (286, 261, 346, 297, 403, 280),
        300: (328, 298, 394, 339, 464, 316),
    },
    "al": {
        2.5: (14, 13.5, 16.5, 15.5, 18.5, 18.5),
        4: (18.5, 17.5, 22, 21, 25, 24),
        6: (24, 23, 28, 27, 32, 30),
        10: (32, 31, 39, 36, 44, 39),
        16: (43, 41, 53, 48, 59, 50),
        25: (57, 53, 70, 62, 73, 64),
        35: (70, 65, 86, 77, 90, 77),
        50: (84, 78, 104, 92, 110, 91),
        70: (107, 98, 133, 116, 140, 112),
        95: (129, 118, 161, 139, 170, 132),
        120: (149, 135, 186, 160, 197, 150),
        150: (170, 155, 204, 176, 227, 169),
        185: (194, 176, 230, 199, 259, 190),
        240: (227, 207, 269, 232, 305, 218),
        300: (261, 237, 306, 265, 351, 247),
    },
}

# 5.2.3 Tabelle 7 — VPE/EPR, 3 belastete Leiter, Cu/Al, 90 °C
_T7 = {
    "cu": {
        1.5: (17, 16.5, 20, 19.5, 22, 21),
        2.5: (23, 22, 28, 26, 30, 30),
        4: (31, 30, 37, 35, 40, 36),
        6: (40, 38, 48, 44, 52, 44),
        10: (54, 51, 66, 60, 71, 58),
        16: (73, 68, 88, 80, 96, 75),
        25: (95, 89, 117, 105, 119, 96),
        35: (117, 109, 144, 128, 147, 115),
        50: (141, 130, 175, 154, 179, 135),
        70: (179, 164, 222, 194, 229, 167),
        95: (216, 197, 269, 233, 278, 197),
        120: (249, 227, 312, 268, 322, 223),
        150: (285, 259, 342, 300, 371, 251),
        185: (324, 295, 384, 340, 424, 281),
        240: (380, 346, 450, 398, 500, 324),
        300: (435, 396, 514, 455, 576, 365),
    },
    "al": {
        2.5: (19, 18, 22, 21, 24, 22),
        4: (25, 24, 29, 28, 32, 28),
        6: (32, 31, 38, 35, 41, 35),
        10: (44, 41, 52, 48, 57, 46),
        16: (58, 55, 71, 64, 76, 59),
        25: (76, 71, 93, 84, 90, 75),
        35: (94, 87, 116, 103, 112, 90),
        50: (113, 104, 140, 124, 136, 106),
        70: (142, 131, 179, 156, 174, 130),
        95: (171, 157, 217, 188, 211, 154),
        120: (197, 180, 251, 216, 245, 174),
        150: (226, 206, 267, 240, 283, 197),
        185: (256, 233, 300, 272, 323, 220),
        240: (300, 273, 351, 318, 382, 253),
        300: (344, 313, 402, 364, 440, 286),
    },
}

# (Isolierung, Anzahl belastete Leiter) -> Belastbarkeitstabelle
_BELASTBARKEIT = {
    ("pvc", 2): _T4,
    ("vpe", 2): _T5,
    ("pvc", 3): _T6,
    ("vpe", 3): _T7,
}

# --- Verlegearten E/F/G (frei in Luft), 5.2.3 Tabellen 12–15 --------------------
# Spalten-Reihenfolge je Zeile:
#   (E 2-Leiter, E 3-Leiter, F 2-Leiter, F 3-Leiter,
#    F 3-Leiter eben/Berührung, G horizontal, G vertikal)
# None = in der Tabelle kein Wert (Querschnitt für diese Anordnung nicht vorgesehen).

# 5.2.3 Tabelle 12 — PVC, Cu, 70 °C
_T12 = {
    1.5: (22, 18.5, None, None, None, None, None),
    2.5: (30, 25, None, None, None, None, None),
    4: (40, 34, None, None, None, None, None),
    6: (51, 43, None, None, None, None, None),
    10: (70, 60, None, None, None, None, None),
    16: (94, 80, None, None, None, None, None),
    25: (119, 101, 131, 110, 114, 146, 130),
    35: (148, 126, 162, 137, 143, 181, 162),
    50: (180, 153, 196, 167, 174, 219, 197),
    70: (232, 196, 251, 216, 225, 281, 254),
    95: (282, 238, 304, 264, 275, 341, 311),
    120: (328, 276, 352, 308, 321, 396, 362),
    150: (379, 319, 406, 356, 372, 456, 419),
    185: (434, 364, 463, 409, 427, 521, 480),
    240: (514, 430, 546, 485, 507, 615, 569),
    300: (593, 497, 629, 561, 587, 709, 659),
    400: (None, None, 754, 656, 689, 852, 795),
    500: (None, None, 868, 749, 789, 982, 920),
    630: (None, None, 1005, 855, 905, 1138, 1070),
}

# 5.2.3 Tabelle 13 — PVC, Al, 70 °C
_T13 = {
    1.5: (23, 19.5, None, None, None, None, None),
    4: (31, 26, None, None, None, None, None),
    6: (39, 33, None, None, None, None, None),
    10: (54, 46, None, None, None, None, None),
    16: (73, 61, None, None, None, None, None),
    25: (89, 78, 98, 84, 87, 112, 99),
    35: (111, 96, 122, 105, 109, 139, 124),
    50: (135, 117, 149, 128, 133, 169, 152),
    70: (173, 150, 192, 166, 173, 217, 196),
    95: (210, 183, 235, 203, 212, 265, 241),
    120: (244, 212, 273, 237, 247, 308, 282),
    150: (282, 245, 316, 274, 287, 356, 327),
    185: (322, 280, 363, 315, 330, 407, 376),
    240: (380, 330, 430, 375, 392, 482, 447),
    300: (439, 381, 497, 434, 455, 557, 519),
    400: (None, None, 600, 526, 552, 671, 629),
    500: (None, None, 694, 610, 640, 775, 730),
    630: (None, None, 808, 711, 746, 900, 852),
}

# 5.2.3 Tabelle 14 — VPE/EPR, Cu, 90 °C
_T14 = {
    1.5: (26, 23, None, None, None, None, None),
    2.5: (36, 32, None, None, None, None, None),
    4: (49, 42, None, None, None, None, None),
    6: (63, 54, None, None, None, None, None),
    10: (86, 75, None, None, None, None, None),
    16: (115, 100, None, None, None, None, None),
    25: (149, 127, 161, 135, 141, 182, 161),
    35: (185, 158, 200, 169, 176, 226, 201),
    50: (225, 192, 242, 207, 216, 275, 246),
    70: (289, 246, 310, 268, 279, 353, 318),
    95: (352, 298, 377, 328, 342, 430, 389),
    120: (410, 346, 437, 383, 400, 500, 454),
    150: (473, 399, 504, 444, 464, 577, 527),
    185: (542, 456, 575, 510, 533, 661, 605),
    240: (641, 538, 679, 607, 634, 781, 719),
    300: (741, 621, 783, 703, 736, 902, 833),
    400: (None, None, 940, 823, 868, 1085, 1008),
    500: (None, None, 1083, 946, 998, 1253, 1169),
    630: (None, None, 1254, 1088, 1151, 1454, 1362),
}

# 5.2.3 Tabelle 15 — VPE/EPR, Al, 90 °C (IEC 60364-5-52 Tab. B.52.13)
# ACHTUNG, Spalte "Verlegeart E, 2 belastete Leiter" (Index 0):
# In der Quelle (NIN-PDF) ist genau diese Spalte ab 50 mm² defekt gedruckt —
# die Werte sind physikalisch unmöglich (2 belastete Leiter < 3 belastete Leiter,
# z.B. 50 mm²: 135 < 146; 70: 164 < 187) und 300 mm² zeigt "5433" (Scan-Glitch).
# Die kleinen Querschnitte 1,5–35 mm² sind dagegen sauber und konsistent (2L ≥ 3L)
# und daher hier eingetragen. Für ≥50 mm² liess sich kein autoritativer Wert
# verifizieren (nur ±3 % genaue Rekonstruktion möglich); bewusst None gelassen, um
# bei der Querschnittswahl keinen zu kleinen (= unsicheren) Leiter auszuwählen.
# F/G sowie die E-3-Leiter-Spalte stimmen über alle Grössen mit der Norm überein.
_T15 = {
    1.5: (28, 24, None, None, None, None, None),
    4: (38, 32, None, None, None, None, None),
    6: (49, 42, None, None, None, None, None),
    10: (67, 58, None, None, None, None, None),
    16: (91, 77, None, None, None, None, None),
    25: (108, 97, 121, 103, 107, 138, 122),
    35: (135, 120, 150, 129, 135, 172, 153),
    50: (None, 146, 184, 159, 165, 210, 188),
    70: (None, 187, 237, 206, 215, 271, 244),
    95: (None, 227, 289, 253, 264, 332, 300),
    120: (None, 263, 337, 296, 308, 387, 351),
    150: (None, 304, 389, 343, 358, 448, 408),
    185: (None, 347, 447, 395, 413, 515, 470),
    240: (None, 409, 530, 471, 492, 611, 561),
    300: (None, 471, 613, 547, 571, 708, 652),
    400: (None, None, 740, 663, 694, 856, 792),
    500: (None, None, 856, 770, 806, 991, 921),
    630: (None, None, 996, 899, 942, 1154, 1077),
}

# (Isolierung, Material) -> E/F/G-Tabelle
_EFG = {
    ("pvc", "cu"): _T12,
    ("pvc", "al"): _T13,
    ("vpe", "cu"): _T14,
    ("vpe", "al"): _T15,
}

# E/F/G-Verlegeart -> Spaltenindex (abhängig von Anzahl belastete Leiter).
# F_eben/G_h/G_v sind bauartbedingt 3 belastete Leiter (Leiterzahl egal).
_EFG_COL = {
    "E":      {2: 0, 3: 1},
    "F":      {2: 2, 3: 3},
    "F_eben": {2: 4, 3: 4},
    "G_h":    {2: 5, 3: 5},
    "G_v":    {2: 6, 3: 6},
}

# --- Umgebungstemperatur Luft, 5.2.3 Tabelle 18 (Spalten PVC / VPE+EPR) ----------
_TEMP_LUFT = {
    10: (1.22, 1.15), 15: (1.17, 1.12), 20: (1.12, 1.08), 25: (1.06, 1.04),
    30: (1.00, 1.00), 35: (0.94, 0.96), 40: (0.87, 0.91), 45: (0.79, 0.87),
    50: (0.71, 0.82), 55: (0.61, 0.76), 60: (0.50, 0.71), 65: (None, 0.65),
    70: (None, 0.58), 75: (None, 0.50), 80: (None, 0.41),
}

# --- Bodentemperatur (Verlegeart D), 5.2.3 Tabelle 19 (Spalten PVC / XLPE+EPR) ---
_TEMP_BODEN = {
    10: (1.10, 1.07), 15: (1.05, 1.04), 20: (1.00, 1.00), 25: (0.95, 0.96),
    30: (0.89, 0.93), 35: (0.84, 0.89), 40: (0.77, 0.85), 45: (0.71, 0.80),
    50: (0.63, 0.76), 55: (0.55, 0.71), 60: (0.45, 0.65), 65: (None, 0.60),
    70: (None, 0.53), 75: (None, 0.46), 80: (None, 0.38),
}

# --- Häufung gebündelt, 5.2.3 Tabelle 21 Zeile 1 (Anzahl Stromkreise -> Faktor) --
_HAEUFUNG_GEBUENDELT = {
    1: 1.00, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60, 6: 0.57, 7: 0.54, 8: 0.52,
    9: 0.50, 12: 0.45, 16: 0.41, 20: 0.38,
}

# Standard-Nennströme Schutzorgane [A] (Hinweis für die UI)
NENNSTROEME_STANDARD = [6, 10, 13, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250]


def _iso_spalte(isolierung: str) -> int:
    """Spaltenindex in den Temperatur-Tabellen: PVC=0, VPE/EPR=1."""
    return 0 if str(isolierung).lower() == "pvc" else 1


def _interpoliere(tabelle: dict, temp: float, spalte: int) -> Optional[float]:
    """Korrekturfaktor bei Temperatur `temp` aus einer Temperatur-Tabelle.
    Linear zwischen den Stützstellen; ausserhalb wird auf den Rand geklemmt.
    None, wenn die Spalte in diesem Bereich nicht definiert ist (z.B. PVC > 60°C)."""
    temps = sorted(tabelle.keys())
    if temp <= temps[0]:
        return tabelle[temps[0]][spalte]
    if temp >= temps[-1]:
        return tabelle[temps[-1]][spalte]
    # exakte Stützstelle?
    if temp in tabelle:
        return tabelle[temp][spalte]
    # Nachbarn finden
    unter = max(t for t in temps if t < temp)
    ober = min(t for t in temps if t > temp)
    f_u = tabelle[unter][spalte]
    f_o = tabelle[ober][spalte]
    if f_u is None or f_o is None:
        # Teilbereich nicht definiert -> konservativ den definierten Nachbarn nehmen
        return f_o if f_u is None else f_u
    anteil = (temp - unter) / (ober - unter)
    return f_u + (f_o - f_u) * anteil


def haeufungsfaktor(anzahl_kreise: int) -> float:
    """Häufungsfaktor (gebündelt) für `anzahl_kreise` Stromkreise.
    Zwischenwerte werden auf den nächsthöheren tabellierten Wert aufgerundet
    (konservativ = kleinerer Faktor)."""
    n = max(1, int(anzahl_kreise or 1))
    keys = sorted(_HAEUFUNG_GEBUENDELT.keys())
    if n >= keys[-1]:
        return _HAEUFUNG_GEBUENDELT[keys[-1]]
    passend = min(k for k in keys if k >= n)
    return _HAEUFUNG_GEBUENDELT[passend]


def korrekturfaktoren(
    *, isolierung: str, verlegeart: str, umgebungstemp: float, anzahl_kreise: int
) -> dict:
    """Liefert f_temp, f_haeufung, f_total + Hinweise."""
    spalte = _iso_spalte(isolierung)
    warnungen = []
    if verlegeart == "D":
        f_temp = _interpoliere(_TEMP_BODEN, umgebungstemp, spalte)
        f_haeufung = 1.0
        if int(anzahl_kreise or 1) > 1:
            warnungen.append(
                "Häufung im Erdreich: Verlegeart D nutzt andere Faktoren "
                "(Tab. 22/23, hier nicht hinterlegt) — Häufung wird mit 1.0 gerechnet."
            )
    else:
        f_temp = _interpoliere(_TEMP_LUFT, umgebungstemp, spalte)
        f_haeufung = haeufungsfaktor(anzahl_kreise)

    if f_temp is None:
        warnungen.append(
            f"Für {ISOLIERUNGEN.get(isolierung, isolierung)} ist diese Temperatur "
            "nicht zulässig (Betriebstemperatur überschritten)."
        )
        f_temp = 0.0
    f_total = round(f_temp * f_haeufung, 4)
    return {
        "f_temp": round(f_temp, 3),
        "f_haeufung": round(f_haeufung, 3),
        "f_total": f_total,
        "warnungen": warnungen,
    }


def _ist_efg(verlegeart: str) -> bool:
    return verlegeart in _EFG_COL


def belastbarkeit_tabelle(
    isolierung: str, leiter: int, material: str, verlegeart: str, querschnitt: float
) -> Optional[float]:
    """Tabellen-Belastbarkeit [A] (unkorrigiert) oder None, wenn nicht vorhanden."""
    isolierung = str(isolierung).lower()
    material = str(material).lower()
    if _ist_efg(verlegeart):
        zeilen = _EFG.get((isolierung, material))
        if not zeilen or querschnitt not in zeilen:
            return None
        spalte = _EFG_COL[verlegeart].get(int(leiter), _EFG_COL[verlegeart][3])
        return zeilen[querschnitt][spalte]
    # Verlegearten A1–D
    tab = _BELASTBARKEIT.get((isolierung, int(leiter)))
    if not tab or verlegeart not in _VA_INDEX:
        return None
    zeilen = tab.get(material)
    if not zeilen or querschnitt not in zeilen:
        return None
    return zeilen[querschnitt][_VA_INDEX[verlegeart]]


def querschnitte_liste(
    isolierung: str, leiter: int, material: str, verlegeart: str = "B2"
) -> list[float]:
    isolierung = str(isolierung).lower()
    material = str(material).lower()
    if _ist_efg(verlegeart):
        return sorted(_EFG.get((isolierung, material), {}).keys())
    tab = _BELASTBARKEIT.get((isolierung, int(leiter)))
    if not tab:
        return []
    return sorted(tab.get(material, {}).keys())


def bestimme_querschnitt(
    *,
    strom: float,
    isolierung: str,
    leiter: int,
    material: str,
    verlegeart: str,
    umgebungstemp: float = 30.0,
    anzahl_kreise: int = 1,
) -> dict:
    """Kleinster Querschnitt, dessen korrigierte Belastbarkeit Iz >= strom (In) ist.

    Gibt ein Dict mit Ergebnis, Faktoren und einer Tabelle aller Querschnitte
    (zum Nachvollziehen) zurück.
    """
    isolierung = str(isolierung).lower()
    material = str(material).lower()
    fehler = []

    if verlegeart not in _VA_INDEX and not _ist_efg(verlegeart):
        fehler.append("Verlegeart unbekannt.")
    # Bauartbedingt 3-Leiter-Verlegearten (F eben / G) immer als 3 rechnen
    if verlegeart in VERLEGEART_NUR_3L:
        leiter = 3
    if _ist_efg(verlegeart):
        if (isolierung, material) not in _EFG:
            fehler.append("Kombination Isolierung / Material nicht hinterlegt.")
    elif (isolierung, int(leiter)) not in _BELASTBARKEIT:
        fehler.append("Kombination Isolierung / Anzahl Leiter nicht hinterlegt.")
    if not strom or float(strom) <= 0:
        fehler.append("Bemessungsstrom fehlt.")
    if fehler:
        return {"fehler": fehler}

    kf = korrekturfaktoren(
        isolierung=isolierung, verlegeart=verlegeart,
        umgebungstemp=umgebungstemp, anzahl_kreise=anzahl_kreise,
    )
    f_total = kf["f_total"]
    strom = float(strom)
    # benötigte unkorrigierte Tabellen-Belastbarkeit
    benoetigt_tabelle = (strom / f_total) if f_total > 0 else None

    querschnitte = querschnitte_liste(isolierung, leiter, material, verlegeart)

    uebersicht = []
    gewaehlt = None
    for qs in querschnitte:
        i_tab = belastbarkeit_tabelle(isolierung, leiter, material, verlegeart, qs)
        iz = round(i_tab * f_total, 1) if i_tab is not None else None
        passt = iz is not None and iz >= strom
        uebersicht.append({"querschnitt": qs, "i_tabelle": i_tab, "iz": iz, "passt": passt})
        if gewaehlt is None and passt:
            gewaehlt = {"querschnitt": qs, "i_tabelle": i_tab, "iz": iz}

    if gewaehlt is None and not any(u["i_tabelle"] is not None for u in uebersicht):
        kf["warnungen"].append(
            "Für diese Verlegeart/Material-Kombination sind keine Werte hinterlegt "
            "(z.B. VPE/Aluminium mehradrig frei in Luft) — bitte direkt in der NIN prüfen."
        )
    elif gewaehlt is None:
        max_qs = querschnitte[-1] if querschnitte else "?"
        kf["warnungen"].append(
            f"Kein Querschnitt bis {max_qs} mm² reicht aus — Verlegeart/Bedingungen prüfen "
            "oder parallele Leiter / Verlegeart mit höherer Belastbarkeit wählen."
        )

    return {
        "ergebnis": gewaehlt,
        "benoetigt_tabelle": round(benoetigt_tabelle, 1) if benoetigt_tabelle else None,
        "faktoren": kf,
        "uebersicht": uebersicht,
        "eingang": {
            "strom": strom,
            "isolierung": isolierung,
            "isolierung_label": ISOLIERUNGEN.get(isolierung, isolierung),
            "leiter": int(leiter),
            "material": material,
            "material_label": MATERIALIEN.get(material, material),
            "verlegeart": verlegeart,
            "verlegeart_label": VERLEGEART_LABEL.get(verlegeart, verlegeart),
            "umgebungstemp": umgebungstemp,
            "anzahl_kreise": int(anzahl_kreise or 1),
        },
        "fehler": [],
    }
