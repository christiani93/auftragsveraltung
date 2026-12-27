"""Richtwerte von Drehstrom-Verteiltransformatoren (öl-gekühlt, SIEMENS/FITformer)
— Tabelle 29.14. Für die Berechnung einer Einspeisung: liefert den
Kurzschlussstrom auf der Niederspannungsseite (Trafo-Sekundär = Speisepunkt).

Zusammenhang (geprüft mit den Tabellenwerten, 400 V Leiter-Leiter):
    I_N   = S_N / (√3 · U_LL)
    I_k3  = U_LL / (√3 · Z_T)        (dreipoliger Kurzschluss, Sekundärklemmen)
Beispiel 100 kVA: I_N = 100000/(√3·400) = 144 A, I_k3 = 400/(√3·0.064 Ω) = 3.6 kA.

Die Impedanzen R_T / X_T / Z_T sind auf die 400-V-Seite bezogen [mΩ]. Für einen
weiter entfernten Punkt wird ein Speisekabel (Trafo → Hauptverteilung) addiert.
Reine Richtwerte — im Zweifel die Werte des konkreten Trafos / VNB verwenden.
"""
from __future__ import annotations

import math
from typing import Optional

U_LL = 400.0  # Leiter-Leiter-Nennspannung Sekundärseite [V]
U_LN = 230.0  # Leiter-Neutral [V]
RHO_CU = 0.0175  # spez. Widerstand Kupfer [Ω·mm²/m]
RHO_AL = 0.0286
X_KABEL_PRO_M = 0.00008  # Reaktanzbelag Niederspannungskabel ~0.08 mΩ/m [Ω/m]

# Pro Zeile: kVA, I_N[A], P0[W], P_Cu[W], u_K[%], u_R[%], u_S[%],
#            R_T[mΩ], X_T[mΩ], Z_T[mΩ], I_k1[kA], I_k2[kA], I_k3[kA]
_FELDER = ("kva", "in_a", "p0_w", "pcu_w", "uk_prozent", "ur_prozent", "us_prozent",
           "rt_mohm", "xt_mohm", "zt_mohm", "ik1_ka", "ik2_ka", "ik3_ka")
_ROHDATEN = [
    (100,  144,  130, 1250, 4, 1.25, 3.80, 20.00, 60.79, 64.00, 3.60, 3.13, 3.60),
    (160,  231,  189, 1750, 4, 1.09, 3.85, 10.94, 38.48, 40.00, 5.77, 5.00, 5.77),
    (250,  361,  270, 2350, 4, 0.94, 3.89, 6.02, 24.88, 25.60, 9.02, 7.81, 9.02),
    (400,  577,  387, 3250, 4, 0.81, 3.92, 3.25, 15.67, 16.00, 14.43, 12.50, 14.43),
    (630,  909,  540, 4600, 4, 0.73, 3.93, 1.86, 9.99, 10.16, 22.73, 19.69, 22.73),
    (1000, 1443, 693, 7600, 6, 0.76, 5.95, 1.22, 9.52, 9.60, 24.06, 20.83, 24.06),
    (1250, 1804, 855, 9500, 6, 0.76, 5.95, 0.97, 7.62, 7.68, 30.07, 26.04, 30.07),
    (1600, 2309, 1080, 12000, 6, 0.75, 5.95, 0.75, 5.95, 6.00, 38.49, 33.33, 38.49),
    (2000, 2887, 1305, 15000, 6, 0.75, 5.95, 0.60, 4.76, 4.80, 48.11, 41.67, 48.11),
    (2500, 3608, 1575, 18500, 6, 0.74, 5.95, 0.47, 3.81, 3.84, 60.14, 52.08, 60.14),
]

TRAFOS = [dict(zip(_FELDER, r)) for r in _ROHDATEN]
TRAFO_KVA = [t["kva"] for t in TRAFOS]


def trafo_fuer_kva(kva) -> Optional[dict]:
    try:
        ziel = float(kva)
    except (TypeError, ValueError):
        return None
    for t in TRAFOS:
        if abs(t["kva"] - ziel) < 0.5:
            return t
    return None


def berechne_einspeisung(
    *,
    kva,
    kabel_laenge: float = 0.0,
    kabel_querschnitt: float = 0.0,
    adern_parallel: int = 1,
    material: str = "cu",
    trafo_anzahl: int = 1,
) -> dict:
    """Kurzschlussstrom am Speisepunkt (Trafo-Sekundär) und — bei angegebenem
    Speisekabel — an der Hauptverteilung.

    Dreipoliger Kurzschluss: I_k3 = U_LL / (√3 · Z), mit
    Z = sqrt((R_T + R_Kabel)² + (X_T + X_Kabel)²). R_Kabel/X_Kabel beziehen sich
    auf eine Ader (dreiphasig); R_Kabel = ρ·L/(A·n), X_Kabel = x'·L/n.

    ``trafo_anzahl`` > 1: mehrere baugleiche Trafos parallel auf dieselbe
    Sammelschiene. Ihre Impedanzen liegen parallel → Z_T wird durch die Anzahl
    geteilt, der Kurzschlussstrom an der Sammelschiene steigt entsprechend
    (z.B. 2× 630 kVA ⇒ ~doppelter Ik). Ein optionales Speisekabel liegt NACH
    der Sammelschiene (gemeinsamer Abgang zur Hauptverteilung).
    """
    t = trafo_fuer_kva(kva)
    if t is None:
        return {"fehler": "Kein Trafo für diese Nennleistung hinterlegt."}

    rho = RHO_AL if str(material).lower() == "al" else RHO_CU
    L = float(kabel_laenge or 0)
    A = float(kabel_querschnitt or 0)
    n = max(int(adern_parallel or 1), 1)
    m = max(int(trafo_anzahl or 1), 1)  # Anzahl parallele Trafos

    # Trafo-Impedanz an der gemeinsamen Sammelschiene: m Trafos parallel → /m
    rt = t["rt_mohm"] / 1000.0 / m
    xt = t["xt_mohm"] / 1000.0 / m

    r_kabel = (rho * L / A / n) if (L > 0 and A > 0) else 0.0
    x_kabel = (X_KABEL_PRO_M * L / n) if L > 0 else 0.0

    r_ges = rt + r_kabel
    x_ges = xt + x_kabel
    z_ges = math.hypot(r_ges, x_ges)
    ik3 = U_LL / (math.sqrt(3) * z_ges) if z_ges > 0 else None

    # Einpoliger (L-PE/L-N) Kurzschlussstrom am Speisepunkt: Richtwert aus der
    # Tabelle (I_k1), bei m parallelen Trafos ×m (Schleifenwiderstand /m). Für
    # die Weiterverwendung im IK-/Leitungs-Rechner als "IK am Anfang" wird dieser
    # Wert, reduziert um das Speisekabel, geliefert.
    ik1_trafo_einzel = t["ik1_ka"] * 1000.0
    ik1_trafo = ik1_trafo_einzel * m
    rs1_trafo = U_LN / ik1_trafo if ik1_trafo > 0 else None
    # einphasige Schleife des Speisekabels (Hin- und Rückleiter)
    r_schleife_kabel = (2 * rho * L / A / n) if (L > 0 and A > 0) else 0.0
    ik1_hv = None
    if rs1_trafo is not None:
        rs1_hv = rs1_trafo + r_schleife_kabel
        ik1_hv = U_LN / rs1_hv if rs1_hv > 0 else None

    hat_kabel = L > 0 and A > 0
    return {
        "trafo": t,
        "material": str(material).lower(),
        "anzahl": m,
        "kabel": {"laenge": L, "querschnitt": A, "parallel": n} if hat_kabel else None,
        "r_ges_mohm": r_ges * 1000.0,
        "x_ges_mohm": x_ges * 1000.0,
        "z_ges_mohm": z_ges * 1000.0,
        # Speisepunkt (Sammelschiene) — Tabellenwert × Anzahl paralleler Trafos:
        "ik3_trafo_a": t["ik3_ka"] * 1000.0 * m,
        "ik2_trafo_a": t["ik2_ka"] * 1000.0 * m,
        "ik1_trafo_a": ik1_trafo,
        # nach dem Speisekabel (Hauptverteilung):
        "ik3_a": ik3,
        "ik1_a": ik1_hv,
        "fehler": None,
    }


def trafos_json() -> dict:
    return {"trafos": TRAFOS, "kva_liste": TRAFO_KVA}
