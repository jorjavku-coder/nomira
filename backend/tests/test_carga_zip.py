"""Carga de recibos en un .zip: cada PDF de adentro se procesa como si se hubiera subido suelto."""
import io
import zipfile

from app import models as m
from app.config import ajustes
from app.sinteticos import BASE, crear_pdf, recibo

ENE1, ENE2, FEB1 = "01-15 de Enero de 2025", "16-31 de Enero de 2025", "01-15 de Febrero de 2025"


def _zip(miembros: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, datos in miembros.items():
            z.writestr(nombre, datos)
    return buf.getvalue()


def _sube(org, eid, nombre, datos):
    return org.c.post(f"/api/expedientes/{eid}/documentos", headers=org.h,
                      files=[("archivos", (nombre, datos, "application/zip"))])


def test_zip_con_varios_pdf_se_procesa_como_carga_suelta(org, db):
    eid = org.expediente()
    a = crear_pdf([recibo(ENE1, BASE, num="1")])
    b = crear_pdf([recibo(ENE2, BASE, num="2")])
    c = crear_pdf([recibo(FEB1, BASE, num="3")])
    datos = _zip({"2025/enero_1.pdf": a, "2025/enero_2.pdf": b, "2025/febrero_1.PDF": c, "notas.txt": b"hola",
                  "__MACOSX/2025/._enero_1.pdf": b"basura de mac", ".DS_Store": b"x", "2025/": b""})
    r = _sube(org, eid, "recibos.zip", datos)
    assert r.status_code == 201, r.text
    res = r.json()
    aceptados = [x["nombre"] for x in res if x["aceptado"]]
    assert aceptados == ["recibos.zip › 2025/enero_1.pdf", "recibos.zip › 2025/enero_2.pdf", "recibos.zip › 2025/febrero_1.PDF"]
    rechazado = [x for x in res if not x["aceptado"]]
    assert len(rechazado) == 1 and rechazado[0]["nombre"] == "recibos.zip › notas.txt" and "No es un PDF" in rechazado[0]["motivo"]
    assert db.query(m.Documento).count() == 3
    assert {q["quincena"] for q in org.resultado(eid)["quincenas"] if q["estado"] == "con_prestaciones"} == {"2025-01-Q1", "2025-01-Q2", "2025-02-Q1"}


def test_zip_y_pdf_sueltos_juntos_y_repetidos(org, db):
    eid = org.expediente()
    a = crear_pdf([recibo(ENE1, BASE, num="1")])
    b = crear_pdf([recibo(ENE2, BASE, num="2")])
    r = org.c.post(f"/api/expedientes/{eid}/documentos", headers=org.h, files=[
        ("archivos", ("suelto.pdf", a, "application/pdf")),
        ("archivos", ("lote.zip", _zip({"a_otra_vez.pdf": a, "b.pdf": b}), "application/zip"))])
    assert r.status_code == 201, r.text
    res = r.json()
    assert [x["aceptado"] for x in res] == [True, False, True]
    assert res[1]["duplicado_de"] == res[0]["documento_id"]
    assert db.query(m.Documento).count() == 2


def test_zip_danado_falso_o_sin_pdf(org, db):
    eid = org.expediente()
    assert _sube(org, eid, "falso.zip", b"no soy zip").status_code == 415
    assert _sube(org, eid, "roto.zip", b"PK\x03\x04" + b"\x00" * 40).status_code == 422
    assert _sube(org, eid, "vacio.zip", _zip({"leeme.txt": b"x"})).status_code == 422
    interno = _sube(org, eid, "z.zip", _zip({"malo.pdf": b"%PDF-1.7 basura", "otro.zip": _zip({"x.pdf": b"%PDF"})})).json()
    assert [x["aceptado"] for x in interno] == [False, False]
    assert "ZIP dentro de otro ZIP" in interno[1]["motivo"]
    assert db.query(m.Documento).count() == 0


def test_limites_de_la_carga(org, db, monkeypatch):
    eid = org.expediente()
    pdfs = {f"r{i}.pdf": crear_pdf([recibo(ENE1, BASE, num=str(i))]) for i in range(3)}
    monkeypatch.setattr(ajustes(), "max_pdf_por_carga", 2)
    r = _sube(org, eid, "muchos.zip", _zip(pdfs))
    assert r.status_code == 413 and "máximo es 2" in r.json()["detail"]
    monkeypatch.setattr(ajustes(), "max_pdf_por_carga", 300)
    # «Bomba zip»: lo descomprimido rebasa el límite aunque el .zip pese poco
    monkeypatch.setattr(ajustes(), "max_mb_zip_descomprimido", 1)
    bomba = _zip({"grande.pdf": b"%PDF-" + b"0" * (3 * 1024 * 1024)})
    assert len(bomba) < 100_000
    assert _sube(org, eid, "bomba.zip", bomba).status_code == 413
    assert db.query(m.Documento).count() == 0


def test_nombres_con_acentos_de_zip_de_windows(org):
    class SinUtf8(zipfile.ZipInfo):  # imita un ZIP creado en Windows en español (cp850, sin bandera UTF-8)
        def _encodeFilenameFlags(self):
            return self.filename.encode("cp850"), self.flag_bits & ~0x800
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(SinUtf8("Año 2025/recibo enero.pdf"), crear_pdf([recibo(ENE1, BASE, num="1")]))
    eid = org.expediente()
    res = _sube(org, eid, "windows.zip", buf.getvalue()).json()
    assert res[0]["aceptado"] and res[0]["nombre"] == "windows.zip › Año 2025/recibo enero.pdf"


def test_prelectura_acepta_zip(org, db):
    datos = _zip({"a.pdf": crear_pdf([recibo(ENE2, BASE, num="2")]), "b.pdf": crear_pdf([recibo(FEB1, BASE, num="3")]),
                  "foto.jpg": b"\xff\xd8\xff"})
    r = org.c.post("/api/expedientes/prelectura", headers=org.h, files=[("archivos", ("todo.zip", datos, "application/zip"))])
    assert r.status_code == 200, r.text
    d = r.json()
    assert [a["nombre"] for a in d["archivos"]] == ["todo.zip › a.pdf", "todo.zip › b.pdf"]
    assert d["sugerencia"]["recibos"] == 2 and d["sugerencia"]["periodo_inicio"] == "2025-01-16"
    assert any("foto.jpg" in a and "No es un PDF" in a for a in d["avisos"])
    assert db.query(m.Documento).count() == 0
