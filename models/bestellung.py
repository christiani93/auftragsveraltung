"""Bestellungs-/Bestellbestaetigungs-Parser fuer das Lager-Modul.

Wuerth stellt die Bestellung (im Shop als "Bestellbestaetigung" angeboten) in
mehreren Datenformaten zum Download bereit. Unterstuetzt werden hier die zwei
praktischsten:

* **openTRANS (XML)** -- selbstbeschreibend, mit Python-Bordmitteln parsebar.
* **ASCII V4** -- Pipe-getrennte Flatfile, eine Kopfzeile + eine Zeile je Position.

Beide liefern dieselbe vereinheitlichte Form::

    {"quelle", "bestellnummer", "datum" (ISO|None), "positionen": [
        {"artikelnummer", "ve", "menge", "einheit", "bezeichnung", "kurzcode", "preis"} ]}

``artikelnummer`` ist die Wuerth-Artikelnummer OHNE Verpackungseinheit (VE) -- in
beiden Formaten ist die VE das letzte Feld/Token, der Rest die Artikelnummer. So
matcht der Schluessel ``normalisiere_bestellnr(artikelnummer)`` exakt die im Lager
gespeicherte ``bestellnummer`` (empirisch gegen die Live-Daten geprueft: dort steht
die Nummer ohne VE-Suffix).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

# UN/ECE-Mengeneinheit -> lesbare Kurzform (openTRANS nutzt die Codes).
_UNIT_MAP = {"C62": "ST", "PCE": "ST", "MTR": "m", "MTK": "m2", "KGM": "kg", "LTR": "l"}


def _to_float(text: Any) -> Optional[float]:
    try:
        return float(str(text).replace(",", "."))
    except (ValueError, AttributeError, TypeError):
        return None


def _split_artikelnummer_ve(aid: str) -> tuple[str, str]:
    """Wuerth-Artikelnummer + VE aus einem SUPPLIER_AID-String trennen. Die VE ist
    das letzte whitespace-getrennte Token; der Rest (zu Einfach-Leerzeichen
    normalisiert) ist die Artikelnummer. '09035  25 068  100' -> ('09035 25 068',
    '100'); '0625250350961   10' -> ('0625250350961', '10')."""
    tokens = (aid or "").split()
    if not tokens:
        return "", ""
    if len(tokens) == 1:
        return tokens[0], ""
    return " ".join(tokens[:-1]), tokens[-1]


# ---- openTRANS (XML) --------------------------------------------------------

def _local(tag: str) -> str:
    """Lokaler Tag-Name ohne Namespace ('{ns}ORDER_ITEM' -> 'ORDER_ITEM')."""
    return tag.rsplit("}", 1)[-1]


def _find(elem, name: str):
    """Erstes direktes/transitives Kind mit lokalem Namen ``name`` (NS-tolerant)."""
    if elem is None:
        return None
    for child in elem.iter():
        if _local(child.tag) == name and child is not elem:
            return child
    return None


def _text(elem, name: str) -> str:
    node = _find(elem, name)
    return (node.text or "").strip() if node is not None else ""


def parse_bestellung_opentrans(roh: bytes) -> Dict[str, Any]:
    root = ET.fromstring(roh)
    header = _find(root, "ORDER_INFO")
    bestellnummer = _text(header, "ALT_CUSTOMER_ORDER_ID") or _text(header, "ORDER_ID")
    datum = (_text(header, "ORDER_DATE") or "").split("T", 1)[0] or None

    positionen: List[Dict[str, Any]] = []
    liste = _find(root, "ORDER_ITEM_LIST")
    for item in (liste if liste is not None else []):
        if _local(item.tag) != "ORDER_ITEM":
            continue
        artnr, ve = _split_artikelnummer_ve(_text(item, "SUPPLIER_AID"))
        if not artnr:
            continue
        einheit = _text(item, "ORDER_UNIT")
        positionen.append({
            "artikelnummer": artnr,
            "ve": ve,
            "menge": _to_float(_text(item, "QUANTITY")),
            "einheit": _UNIT_MAP.get(einheit, einheit),
            "bezeichnung": _text(item, "DESCRIPTION_SHORT"),
            "kurzcode": _text(item, "DESCRIPTION_LONG"),
            "preis": _to_float(_text(item, "PRICE_AMOUNT")),
        })
    return {
        "quelle": "openTRANS (XML)",
        "bestellnummer": bestellnummer,
        "datum": datum,
        "positionen": positionen,
    }


# ---- ASCII V4 ---------------------------------------------------------------

def _decode(roh: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return roh.decode(enc)
        except UnicodeDecodeError:
            continue
    return roh.decode("utf-8", errors="replace")


def _ist_kopfzeile(felder: List[str]) -> bool:
    """Kopfzeile erkennen: Feld 1 ist ein ISO-Datum (JJJJ-MM-TT)."""
    return len(felder) > 1 and len(felder[1]) == 10 and felder[1][4:5] == "-" and felder[1][7:8] == "-"


def parse_bestellung_ascii(roh: bytes) -> Dict[str, Any]:
    text = _decode(roh)
    bestellnummer = ""
    datum: Optional[str] = None
    positionen: List[Dict[str, Any]] = []

    for zeile in text.splitlines():
        if not zeile.strip():
            continue
        f = zeile.split("|")
        if _ist_kopfzeile(f):
            # 0=Kundennr 1=Datum 2=Zeit 3=Bestellnummer
            datum = f[1].strip() or None
            if len(f) > 3:
                bestellnummer = f[3].strip()
            continue
        # Positionszeile: 0+1=Artikelnummer, 2=VE, 3=Menge, 5=Einheit,
        # 6=Kurzcode, 7=Preis, 17=Bezeichnung
        if len(f) < 8:
            continue
        artnr = " ".join((f[0] + " " + f[1]).split())
        if not artnr:
            continue
        positionen.append({
            "artikelnummer": artnr,
            "ve": f[2].strip() if len(f) > 2 else "",
            "menge": _to_float(f[3]) if len(f) > 3 else None,
            "einheit": f[5].strip() if len(f) > 5 else "",
            "bezeichnung": f[17].strip() if len(f) > 17 else "",
            "kurzcode": f[6].strip() if len(f) > 6 else "",
            "preis": _to_float(f[7]) if len(f) > 7 else None,
        })
    return {
        "quelle": "ASCII V4",
        "bestellnummer": bestellnummer,
        "datum": datum,
        "positionen": positionen,
    }


# ---- Dispatcher -------------------------------------------------------------

def parse_bestellung(roh: bytes, dateiname: str = "") -> Dict[str, Any]:
    """Erkennt das Format (openTRANS-XML vs. ASCII) und parst entsprechend."""
    kopf = roh[:512].lstrip()
    ist_xml = (dateiname.lower().endswith(".xml")
               or kopf[:5].lower() == b"<?xml"
               or b"<ORDER" in kopf)
    if ist_xml:
        return parse_bestellung_opentrans(roh)
    return parse_bestellung_ascii(roh)
