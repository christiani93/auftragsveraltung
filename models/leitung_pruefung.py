"""Leitungs-Check ("Rückrechner").

Prüft eine KONKRETE Leitung — fester Querschnitt, Länge, Schutzorgan — gegen
vier NIN-Bedingungen, inkl. aller Korrekturfaktoren:

  1. Überlastschutz / Belastbarkeit:  Iz = I_Tabelle · f_Temp · f_Häufung  ≥  In
  2. Spannungsabfall:                 ΔU%  ≤  Grenzwert (Richtwert 3 %)
  3. Kurzschlussschutz / Abschaltung: IK_min am Leitungsende  ≥  Auslösestrom
  4. Kurzschlussfestigkeit Leiter (therm., 4.3.1 Tab. 2): zulässige Dauer
     t = (k·S/I)² am Leitungsende  ≥  angenommene Abschaltzeit

Statt die Berechnung "welcher Querschnitt für diesen Strom" (querschnitt_berechnung)
dreht dieser Check die Frage um: "reicht DIESER Querschnitt für DIESES Schutzorgan
über DIESE Länge?". Es werden die bestehenden Module wiederverwendet (keine doppelten
Formeln):
  * Belastbarkeit + Korrekturfaktoren -> models.querschnitt_berechnung
  * Schleifenwiderstand / IK / Spannungsabfall + Auslöse-Tabelle -> models.ik_berechnung
  * Thermische Kurzschlussfestigkeit (k-Faktor) -> models.kurzschlussfestigkeit

Ist der Kurzschlussstrom am Leitungsanfang (Speisepunkt) nicht bekannt, wird er
zurückgerechnet: der minimale IK_Anfang (bzw. maximale Rs_Anfang), damit das
Schutzorgan am Leitungsende noch in der geforderten Zeit abschaltet. Bedingung 4
wird in diesem Fall mit dem zurückgerechneten Mindest-IK geprüft (konservativ:
wäre der IK am Anfang höher, würde das Schutzorgan schneller als angenommen
auslösen — die angenommene Abschaltzeit bliebe also die massgebliche Dauer).
"""
from __future__ import annotations

from typing import Optional

from models import ik_berechnung as ik
from models import kurzschlussfestigkeit as ksf
from models import querschnitt_berechnung as qb

# Spannungsabfall-Richtwert [%] (gängige NIN-Empfehlung; einstellbar).
UV_GRENZWERT_DEFAULT = 3.0


def _massgeblich_uv(leiter: int, res: dict) -> tuple[Optional[float], str]:
    """Massgeblicher Spannungsabfall [%] je nach Phasenzahl.
    2 belastete Leiter -> 1-phasig (Bezug 230 V), sonst 3-phasig (400 V)."""
    if int(leiter) <= 2:
        return res.get("uv_prozent_1ph"), "1-phasig"
    return res.get("uv_prozent_3ph"), "3-phasig"


def pruefe_leitung(
    *,
    querschnitt: float,
    laenge: float,
    typ: str,
    nennstrom: Optional[float],
    isolierung: str = "pvc",
    material: str = "cu",
    verlegeart: str = "B2",
    leiter: int = 3,
    umgebungstemp: float = 30.0,
    anzahl_kreise: int = 1,
    abschaltzeit: float = 0.4,
    betriebsstrom: Optional[float] = None,
    ik_anfang: Optional[float] = None,
    rs_anfang: Optional[float] = None,
    sicherheitsfaktor: float = ik.SICHERHEITSFAKTOR_DEFAULT,
    uv_grenzwert: float = UV_GRENZWERT_DEFAULT,
    adern_parallel: int = 1,
) -> dict:
    """Vollständiger Leitungs-Check. Gibt pro Bedingung einen Block + Gesamturteil.

    ``adern_parallel`` > 1: parallel verlegte Adern je Leiter (``querschnitt`` =
    Einzelader). Wirkung: Belastbarkeit ×n, Schleifenwiderstand/IK/Spannungsabfall
    mit Gesamtquerschnitt (Einzelader×n). Für die thermische Kurzschlussfestigkeit
    ist S×n bei gesamtem Ik äquivalent zu S bei Ik/n je Ader — daher ebenfalls
    korrekt mit dem Gesamtquerschnitt gerechnet.
    """
    isolierung = str(isolierung or "pvc").lower()
    material = str(material or "cu").lower()
    querschnitt = float(querschnitt or 0)
    laenge = float(laenge or 0)
    anzahl_kreise = int(anzahl_kreise or 1)
    n_parallel = max(int(adern_parallel or 1), 1)
    querschnitt_wirksam = querschnitt * n_parallel
    sf = float(sicherheitsfaktor or ik.SICHERHEITSFAKTOR_DEFAULT)
    uv_grenzwert = float(uv_grenzwert or UV_GRENZWERT_DEFAULT)
    typ_key = ik.normalisiere_typ(typ)
    In = float(nennstrom) if nennstrom not in (None, "") else None

    # Bauartbedingt 3-Leiter-Verlegearten (F eben / G) immer als 3 rechnen.
    if verlegeart in qb.VERLEGEART_NUR_3L:
        leiter = 3
    leiter = int(leiter or 3)

    fehler = []
    if querschnitt <= 0:
        fehler.append("Querschnitt fehlt.")
    if laenge <= 0:
        fehler.append("Leitungslänge fehlt.")
    if In is None:
        fehler.append("Nennstrom des Schutzorgans fehlt.")
    if fehler:
        return {"fehler": fehler}

    # Spannungsabfall soll beim tatsächlichen Laststrom gerechnet werden; fehlt er,
    # nehmen wir konservativ den Bemessungsstrom In an.
    betriebsstrom_eff = float(betriebsstrom) if betriebsstrom not in (None, "", 0) else In
    betriebsstrom_angenommen = betriebsstrom in (None, "", 0)

    # --- IK/UV-Modul einmal rechnen (liefert r_schleife & Spannungsabfall immer) ---
    res = ik.berechne(
        laenge=laenge,
        querschnitt=querschnitt,
        ik_anfang=ik_anfang,
        rs_anfang=rs_anfang,
        betriebsstrom=betriebsstrom_eff,
        typ=typ_key,
        nennstrom=In,
        abschaltzeit=abschaltzeit,
        sicherheitsfaktor=sf,
        material=material,
        adern_parallel=n_parallel,
    )
    r_schleife = res.get("r_schleife")

    # --- 1) Überlastschutz / Belastbarkeit ----------------------------------------
    kf = qb.korrekturfaktoren(
        isolierung=isolierung, verlegeart=verlegeart,
        umgebungstemp=umgebungstemp, anzahl_kreise=anzahl_kreise,
    )
    i_tab = qb.belastbarkeit_tabelle(isolierung, leiter, material, verlegeart, querschnitt)
    # Parallele Adern: Belastbarkeit ×n (jede Ader trägt einen Teil des Stroms).
    iz = round(i_tab * kf["f_total"] * n_parallel, 1) if i_tab is not None else None
    belastbarkeit = {
        "i_tabelle": i_tab,
        "f_temp": kf["f_temp"],
        "f_haeufung": kf["f_haeufung"],
        "f_total": kf["f_total"],
        "adern_parallel": n_parallel,
        "iz": iz,
        "In": In,
        "bestanden": (iz is not None and iz >= In),
        "warnungen": list(kf["warnungen"]),
    }
    if i_tab is None:
        belastbarkeit["warnungen"].append(
            "Für diesen Querschnitt / diese Verlegeart-/Material-Kombination ist kein "
            "Tabellenwert hinterlegt — Belastbarkeit bitte direkt in der NIN prüfen."
        )
        belastbarkeit["bestanden"] = None

    # --- 2) Spannungsabfall -------------------------------------------------------
    uv_proz, uv_bezug = _massgeblich_uv(leiter, res)
    spannungsabfall = {
        "betriebsstrom": betriebsstrom_eff,
        "betriebsstrom_angenommen": betriebsstrom_angenommen,
        "bezug": uv_bezug,
        "uv_volt_1ph": res.get("uv_1ph"),
        "uv_volt_3ph": res.get("uv_3ph"),
        "uv_prozent_1ph": res.get("uv_prozent_1ph"),
        "uv_prozent_3ph": res.get("uv_prozent_3ph"),
        "uv_prozent_massgeblich": uv_proz,
        "grenzwert": uv_grenzwert,
        "bestanden": (uv_proz is not None and uv_proz <= uv_grenzwert),
    }

    # --- 3) Kurzschlussschutz / Abschaltbedingung ---------------------------------
    erforderlich = ik.erforderlicher_ik(typ_key, In, abschaltzeit)
    startwert_bekannt = (ik_anfang not in (None, "")) or (rs_anfang not in (None, ""))
    abschaltung = {
        "typ_label": ik.SCHUTZORGAN_TYPEN.get(typ_key, ""),
        "abschaltzeit": abschaltzeit,
        "erforderlich": erforderlich,
        # Bei Motorschutz: gewählter (nächstgrösserer) Einstellwert zum Motor-In.
        "motorschutz_einstellwert": (
            ik.motorschutz_einstellwert(In) if typ_key == "motorschutz" and In else None
        ),
        "sicherheitsfaktor": sf,
        "startwert_bekannt": startwert_bekannt,
        "ik_ende": res.get("ik_ende"),
        "ik_min": res.get("ik_min"),
        "bestanden": res.get("bestanden"),
        # Rückrechnung (nur wenn Startwert fehlt):
        "noetig_ik_anfang": None,
        "noetig_rs_anfang": None,
        "unmoeglich": False,
    }
    if erforderlich is None:
        abschaltung["hinweis"] = (
            "Diese Schutzorgan-/Nennstrom-Kombination ist in der Auslöse-Tabelle nicht "
            "enthalten — Abschaltbedingung nicht bewertbar."
        )
    elif not startwert_bekannt and r_schleife is not None:
        # IK Ende >= erforderlich/sf  ->  Rs_total <= U/(erforderlich/sf)
        rs_total_max = ik.U_NENN / (erforderlich / sf)
        rs_anfang_max = rs_total_max - r_schleife
        if rs_anfang_max > 0:
            abschaltung["noetig_rs_anfang"] = round(rs_anfang_max, 3)
            abschaltung["noetig_ik_anfang"] = round(ik.U_NENN / rs_anfang_max, 0)
            abschaltung["hinweis"] = (
                "IK am Anfang nicht angegeben. Damit das Schutzorgan am Leitungsende "
                "noch abschaltet, muss am Speisepunkt IK ≥ "
                f"{abschaltung['noetig_ik_anfang']:.0f} A sein "
                f"(Rs ≤ {abschaltung['noetig_rs_anfang']:.3f} Ω)."
            )
        else:
            abschaltung["unmoeglich"] = True
            abschaltung["hinweis"] = (
                "Schon der Leitungswiderstand allein ist zu gross: selbst bei idealem "
                "Speisepunkt (Rs = 0) löst das Schutzorgan nicht in der geforderten Zeit "
                "aus. Kürzere Leitung oder grösserer Querschnitt nötig."
            )

    # --- 4) Kurzschlussfestigkeit Leiter (thermisch, 4.3.1 Tab. 2) ----------------
    # Geräteklassen-abhängig (siehe ksf.pruefe_leiter_kurzschluss):
    #  * Sicherung  -> strombegrenzend: Katalog-Durchlass-I²t (Energievergleich);
    #                  langsamer Abschmelzbereich: Grenzstrom + Abschaltzeit.
    #  * LS/Motor   -> Ik-Ende + magnetische Momentauslösezeit (~5 ms), sofern Ik
    #                  über dem magnetischen Ansprechstrom liegt.
    # Ik-Ende: gemessen/berechnet, sonst (falls IK-Anfang unbekannt) der für die
    # Abschaltbedingung minimal nötige Ik-Ende.
    ik_fuer_therm = res.get("ik_ende")
    ik_therm_quelle = "ik_ende"
    if ik_fuer_therm is None and erforderlich is not None and sf:
        ik_fuer_therm = erforderlich / sf
        ik_therm_quelle = "mindest_ik_ende"
    kurzschlussfestigkeit = ksf.pruefe_leiter_kurzschluss(
        isolierung=isolierung, material=material, querschnitt=querschnitt_wirksam,
        typ=typ_key, ist_sicherung=ik.ist_sicherung(typ_key),
        erforderlich=erforderlich,
        i_momentan=ik.momentan_ausloesestrom(typ_key, In),
        ik_ende=ik_fuer_therm, abschaltzeit=abschaltzeit,
        nennstrom=In,
    )
    if kurzschlussfestigkeit is not None:
        kurzschlussfestigkeit["ik_quelle"] = ik_therm_quelle

    # --- Gesamturteil -------------------------------------------------------------
    teil = [belastbarkeit["bestanden"], spannungsabfall["bestanden"]]
    if startwert_bekannt and abschaltung["bestanden"] is not None:
        teil.append(abschaltung["bestanden"])
    if kurzschlussfestigkeit is not None:
        teil.append(kurzschlussfestigkeit["bestanden"])
    if any(t is False for t in teil):
        gesamt = False
    elif any(t is None for t in teil) or not startwert_bekannt or abschaltung["unmoeglich"]:
        gesamt = None  # teilweise / unvollständig bewertbar
    else:
        gesamt = True

    return {
        "eingang": {
            "querschnitt": querschnitt,
            "laenge": laenge,
            "typ": typ_key,
            "typ_label": ik.SCHUTZORGAN_TYPEN.get(typ_key, ""),
            "nennstrom": In,
            "isolierung": isolierung,
            "isolierung_label": qb.ISOLIERUNGEN.get(isolierung, isolierung),
            "material": material,
            "material_label": qb.MATERIALIEN.get(material, material),
            "verlegeart": verlegeart,
            "verlegeart_label": qb.VERLEGEART_LABEL.get(verlegeart, verlegeart),
            "leiter": leiter,
            "umgebungstemp": umgebungstemp,
            "anzahl_kreise": anzahl_kreise,
            "adern_parallel": n_parallel,
            "abschaltzeit": abschaltzeit,
        },
        "belastbarkeit": belastbarkeit,
        "spannungsabfall": spannungsabfall,
        "abschaltung": abschaltung,
        "kurzschlussfestigkeit": kurzschlussfestigkeit,
        "gesamt": gesamt,
        "fehler": [],
    }
