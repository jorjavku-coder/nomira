"""Comprobante del Gobierno del Estado de México, formato 2020-2023: «Etiqueta: valor» en el mismo
renglón, totales debajo de las tablas y, con meses largos, el año del periodo cortado en el borde.
Datos 100 % ficticios dibujados con la misma geometría que el formato real."""
import io

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.services import prelectura
from app.services.extraccion import abrir_pdf, extraer_pagina
from app.services.lector_recibos import leer_recibo

H = letter[1]


def comprobante(fecha_pago: str, periodo: str, recibo: str, percepciones, deducciones) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = lambda v: H - v  # noqa: E731
    c.setFont("Helvetica-Bold", 10)
    c.drawCentredString(306, y(116), "COMPROBANTE DE PERCEPCIONES Y DEDUCCIONES")
    izq = [("Nombre:", "PERSONA FICTICIA DE PRUEBA"), ("CURP:", "XXXX000000XXXXXX00"), ("Dependencia:", "SECRETARIA FICTICIA"),
           ("Código", "00000000A00000L"), ("Unidad Admiva:", "OFICINA FICTICIA"), ("Plaza:", "200000000000001"),
           ("Código puesto:", "J0000000"), ("Puesto:", "PUESTO FICTICIO")]
    der = [("Clave de SP:", "900000123"), ("RFC:", "XXXX000000XX0"), ("Clave ISSEMyM:", "000001"), ("CCT:", "C00A000000"),
           ("L-Pago:", "0000000B"), ("Fecha de Pago:", fecha_pago), ("Período de Pago:", periodo)]
    for i, (et, val) in enumerate(izq):
        c.setFont("Helvetica", 9); c.drawRightString(103, y(141 + 12.3 * i), et)
        c.setFont("Helvetica-Bold", 9); c.drawString(105, y(141 + 12.3 * i), val)
    for i, (et, val) in enumerate(der):
        c.setFont("Helvetica", 9); c.drawRightString(458, y(141 + 12.1 * i), et)
        c.setFont("Helvetica-Bold", 9); c.drawString(460, y(141 + 12.1 * i), val)
    neto = sum(p[2] for p in percepciones) - sum(d[2] for d in deducciones)
    c.setFont("Helvetica", 9); c.drawRightString(458, y(225), "Total Neto:")
    c.setFont("Helvetica-Bold", 9); c.drawString(460, y(225), f"${neto:,.2f}")
    c.setFont("Helvetica", 10); c.drawString(139, y(253), "PERCEPCIONES"); c.drawString(393, y(253), "DEDUCCIONES")
    c.setFont("Helvetica", 8)
    for x0, xi in ((50, 260), (320, 530)):
        c.drawString(x0, y(272), "CLAVE"); c.drawString(x0 + 35, y(272), "CONCEPTO"); c.drawString(xi, y(272), "IMPORTE")
    c.setFont("Helvetica-Bold", 8)
    for x0, xi, filas in ((56, 300, percepciones), (326, 570, deducciones)):
        for i, (clave, concepto, imp) in enumerate(filas):
            c.drawString(x0, y(289 + 10 * i), clave); c.drawString(x0 + 29, y(289 + 10 * i), concepto)
            c.drawRightString(xi, y(289 + 10 * i), f"${imp:,.2f}")
    c.setFont("Helvetica", 10)
    c.drawString(45, y(594), "Total de percepciones"); c.drawString(311, y(594), "Total de deducciones")
    c.setFont("Helvetica-Bold", 8)
    c.drawRightString(299, y(594), f"${sum(p[2] for p in percepciones):,.2f}")
    c.drawRightString(569, y(594), f"${sum(d[2] for d in deducciones):,.2f}")
    c.setFont("Helvetica", 10); c.drawString(80, y(611), "CONSTITUYE EL RECIBO DE PAGO CORRESPONDIENTE.")
    c.setFont("Helvetica-Bold", 10); c.drawString(343, y(611), f"RECIBO: {recibo}")
    c.setFont("Helvetica", 10); c.drawString(80, y(640), "SE REALIZÓ EL ABONO EN LA CUENTA No. 00000000000000 EL DÍA: (ficticio)")
    c.drawString(64, y(745), "COMPROBANTE PARA EL SERVIDOR PÚBLICO")
    c.save()
    return buf.getvalue()


PER = [("0102", "SUELDO BASE", 5000.00), ("0105", "GRATIFICACION BUROCRATA", 2500.50), ("0512", "DESPENSA", 471.30)]
DED = [("5408", "IMPUESTO SOBRE LA RENTA", 1200.25), ("5461", "CUOTA SUTEYM", 53.43), ("5540", "CUOTAS DE SERVICIOS DE SALUD", 385.69)]


def _leer(pdf: bytes, tmp_path, nombre="r.pdf"):
    ruta = tmp_path / nombre
    ruta.write_bytes(pdf)
    with abrir_pdf(str(ruta)) as d:
        return leer_recibo(extraer_pagina(d[0], 1)), str(ruta)


def test_lee_encabezado_etiqueta_valor_y_totales_al_pie(tmp_path):
    r, _ = _leer(comprobante("15 de Enero de 2021", "01- 15 de Enero de 2021", "3000001", PER, DED), tmp_path)
    assert r.trabajador_nombre == "PERSONA FICTICIA DE PRUEBA"
    assert (r.clave_servidor, r.plaza, r.num_recibo) == ("900000123", "200000000000001", "3000001")
    assert str(r.periodo_inicio) == "2021-01-01" and str(r.periodo_fin) == "2021-01-15"
    assert (str(r.total_percepciones), str(r.total_deducciones), str(r.total_neto)) == ("7971.80", "1639.37", "6332.43")
    assert [(f.tipo, f.clave, str(f.importe)) for f in r.filas] == [
        ("percepcion", "0102", "5000.00"), ("percepcion", "0105", "2500.50"), ("percepcion", "0512", "471.30"),
        ("deduccion", "5408", "1200.25"), ("deduccion", "5461", "53.43"), ("deduccion", "5540", "385.69")]
    assert r.emisor == "Gobierno del Estado de México" and r.dependencia == "SECRETARIA FICTICIA"


def test_anio_cortado_en_el_periodo_se_toma_de_la_fecha_de_pago(tmp_path):
    r, _ = _leer(comprobante("15 de Septiembre de 2021", "01- 15 de Septiembre de", "3000002", PER, DED), tmp_path)
    assert (str(r.periodo_inicio), str(r.periodo_fin)) == ("2021-09-01", "2021-09-15")
    # Diciembre pagado en enero: el periodo es del año anterior
    r, _ = _leer(comprobante("05 de Enero de 2022", "16- 31 de Diciembre de", "3000003", PER, DED), tmp_path)
    assert (str(r.periodo_inicio), str(r.periodo_fin)) == ("2021-12-16", "2021-12-31")


def test_prelectura_dice_de_donde_son_los_recibos(tmp_path):
    rutas = []
    for i, (pago, per) in enumerate([("15 de Enero de 2021", "01- 15 de Enero de 2021"),
                                     ("29 de Enero de 2021", "16- 31 de Enero de 2021")]):
        _, ruta = _leer(comprobante(pago, per, f"300001{i}", PER, DED), tmp_path, f"r{i}.pdf")
        rutas.append((f"r{i}.pdf", ruta))
    s = prelectura.analizar(rutas)["sugerencia"]
    assert (s["origen"], s["dependencia"], s["identificador_laboral"]) == ("Gobierno del Estado de México", "SECRETARIA FICTICIA", "900000123")
    assert (s["periodo_inicio"], s["periodo_fin"], s["recibos"]) == ("2021-01-01", "2021-01-31", 2)
