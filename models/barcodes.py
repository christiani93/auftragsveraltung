"""Code128-Barcodes als data-URI fuer serverseitiges PDF-Rendering (WeasyPrint).

python-barcode ist reines Python (py3-none-any-Wheel, laeuft auf HostPoint).
Wir liefern SVG statt PNG: SVG haelt die physische mm-Groesse exakt, wird von
WeasyPrint vektoriell gerendert und bleibt damit beim Ausdruck scharf und
scannbar -- unabhaengig von DPI-Umrechnungen.
"""
from __future__ import annotations

import base64
from io import BytesIO


def code128_datauri(code: str | None, *, module_width: float = 0.30,
                    module_height: float = 9.0, quiet_zone: float = 2.0) -> str | None:
    """Erzeugt einen scannbaren Code128 als SVG-data-URI (ohne Klartext darunter --
    der Code steht im PDF separat als Text). Gibt ``None`` zurueck, wenn kein Code
    vorhanden ist oder die Erzeugung scheitert; der Aufrufer zeigt dann nur den
    Code als Text.
    """
    code = (code or "").replace(" ", "").strip()
    if not code:
        return None
    try:
        import barcode
        from barcode.writer import SVGWriter

        buf = BytesIO()
        bc = barcode.get("code128", code, writer=SVGWriter())
        bc.write(buf, options={
            "module_width": module_width,
            "module_height": module_height,
            "quiet_zone": quiet_zone,
            "write_text": False,
        })
        return "data:image/svg+xml;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return None
