"""Novedades legales: lectura del DOF (SIDOF), clasificación por materia, cotejo de periódicos estatales, preferencias y vista pública."""
from datetime import date, timedelta

import httpx

from app.db import SessionLocal
from app.services.novedades import base as nb
from app.services.suscripciones import hoy

HOY = hoy()


def _sidof(fecha: date) -> dict:
    f = fecha.strftime("%d-%m-%Y")
    nota = lambda cod, titulo, org1="PODER EJECUTIVO", org2="SECRETARIA DE GOBERNACION", **kw: {
        "codNota": cod, "titulo": titulo, "codSeccion": "PRIMERA", "fecha": f, "codDiario": 1, "existeHtml": "S",
        "tipoNota": "null", "estado": 2, "pagina": 2, "nombreCodOrgaUno": org1, "codOrgaUno": "PE", "codOrgaDos": org2, **kw}
    return {"messageCode": 200, "response": "OK",
            "NotasMatutinas": [
                nota(900001, "DECRETO por el que se reforman diversas disposiciones de la Ley Federal del Trabajo, en materia de jornada laboral.",
                     org2="SECRETARIA DEL TRABAJO Y PREVISION SOCIAL"),
                nota(900002, "TIPO de cambio para solventar obligaciones denominadas en moneda extranjera pagaderas en la República Mexicana.",
                     org1="BANCO DE MEXICO", org2=None),
                nota(900003, "ACUERDO General por el que se declaran días inhábiles y se suspenden los plazos procesales.",
                     org1="PODER JUDICIAL", org2="ORGANO DE ADMINISTRACION JUDICIAL"),
                nota(900004, "EDICTO", tipoNota="AVISO", codOrgaUno="AV"),
            ],
            "NotasVespertinas": [
                nota(900005, "DECRETO por el que se reforma la Ley Federal para la Prevención e Identificación de Operaciones con Recursos de Procedencia Ilícita.",
                     org2="SECRETARIA DE HACIENDA Y CREDITO PUBLICO"),
            ],
            "NotasExtraordinarias": []}


def _cliente_falso(dias_con_datos: set[date]):
    def responder(req: httpx.Request) -> httpx.Response:
        f = date(*reversed([int(x) for x in req.url.path.rsplit("/", 1)[1].split("-")]))
        if f in dias_con_datos:
            return httpx.Response(200, json=_sidof(f))
        return httpx.Response(200, json={"messageCode": 200, "response": "OK", "NotasMatutinas": [], "NotasVespertinas": [], "NotasExtraordinarias": []})
    return httpx.Client(transport=httpx.MockTransport(responder))


def test_clasificacion():
    mats, rel = nb.clasificar("DECRETO por el que se reforma el Código Fiscal de la Federación", "SECRETARIA DE HACIENDA Y CREDITO PUBLICO")
    assert "fiscal" in mats and rel
    mats, rel = nb.clasificar("TIPO de cambio para solventar obligaciones", "BANCO DE MEXICO")
    assert not rel
    mats, rel = nb.clasificar("ACUERDO General por el que se declaran días inhábiles", "PODER JUDICIAL")
    assert "plazos" in mats and "amparo_judicial" in mats and rel


def test_sincroniza_dof_sin_duplicar():
    with SessionLocal() as db:
        cli = _cliente_falso({HOY})
        r = nb.sincronizar_dof(db, HOY, dias=3, cliente=cli)
        assert r["nuevas"] == 4 and r["errores"] == 0  # el edicto (AVISO) no se guarda
        r2 = nb.sincronizar_dof(db, HOY, dias=3, cliente=cli)
        assert r2["nuevas"] == 0
        pubs = nb.consultar(db, None, solo_relevantes=True)
        titulos = [p.titulo for p in pubs]
        assert not any("TIPO de cambio" in t for t in titulos)
        antilavado = next(p for p in pubs if "Procedencia Ilícita" in p.titulo)
        assert "notarial_inmobiliario" in antilavado.materias and antilavado.edicion == "vespertina"
        assert antilavado.url == f"https://www.dof.gob.mx/nota_detalle.php?codigo=900005&fecha={HOY:%d/%m/%Y}"


def test_error_del_dof_no_rompe():
    def falla(req):
        return httpx.Response(503)
    with SessionLocal() as db:
        r = nb.sincronizar_dof(db, HOY, dias=2, cliente=httpx.Client(transport=httpx.MockTransport(falla)))
        assert r["errores"] == 2 and r["nuevas"] == 0


def test_api_despacho_cotejo_y_preferencias(cliente, org, org2):
    with SessionLocal() as db:
        nb.sincronizar_dof(db, HOY, dias=1, cliente=_cliente_falso({HOY}))
    r = cliente.get("/api/novedades?materia=laboral", headers=org.h)
    assert r.status_code == 200
    j = r.json()
    assert len(j["estados"]) == 32 and any(p["titulo"].startswith("DECRETO") for p in j["publicaciones"])
    assert all(any(mm["clave"] == "laboral" for mm in p["materias"]) for p in j["publicaciones"])

    sumario = """GACETA DEL GOBIERNO
    PODER EJECUTIVO DEL ESTADO
    DECRETO NÚMERO 120.- Por el que se reforman diversas disposiciones del Código Civil del Estado de México en materia de arrendamiento.
    ACUERDO por el que se establecen los días inhábiles del Tribunal Superior de Justicia para el periodo vacacional de diciembre.
    12
    """
    r = cliente.post("/api/novedades/cotejar", headers=org.h,
                     json={"estado": "mex", "fecha": HOY.isoformat(), "texto": sumario, "url": "https://legislacion.edomex.gob.mx/periodico"})
    assert r.status_code == 200, r.text
    assert r.json()["guardadas"] == 2 and r.json()["relevantes"] == 2
    # sin duplicar
    assert cliente.post("/api/novedades/cotejar", headers=org.h,
                        json={"estado": "mex", "fecha": HOY.isoformat(), "texto": sumario}).json()["guardadas"] == 0
    # lo cotejado es solo de ese despacho
    otro = cliente.get("/api/novedades?fuente=mex", headers=org2.h).json()
    assert otro["publicaciones"] == []
    propio = cliente.get("/api/novedades?fuente=mex", headers=org.h).json()["publicaciones"]
    assert len(propio) == 2 and all(p["propia"] for p in propio)

    assert cliente.put("/api/novedades/preferencias", headers=org.h,
                       json={"materias": ["civil_familiar"], "estados": ["mex"], "correo_diario": True}).status_code == 200
    mias = cliente.get("/api/novedades?mias=1", headers=org.h).json()
    assert mias["preferencias"]["correo_diario"] is True and len(mias["publicaciones"]) >= 2
    assert cliente.put("/api/novedades/preferencias", headers=org.h, json={"materias": ["astrologia"]}).status_code == 422


def test_publico_solo_dof(cliente, org):
    with SessionLocal() as db:
        nb.sincronizar_dof(db, HOY, dias=1, cliente=_cliente_falso({HOY}))
    cliente.post("/api/novedades/cotejar", headers=org.h, json={"estado": "jal", "fecha": HOY.isoformat(),
                 "texto": "DECRETO por el que se reforma la Ley del Notariado para el Estado de Jalisco en materia de testamentos."})
    r = cliente.get("/api/publico/novedades?materia=notarial_inmobiliario")
    assert r.status_code == 200
    pubs = r.json()["publicaciones"]
    assert pubs and all(p["fuente"] == "dof" for p in pubs)
    assert cliente.get("/api/publico/novedades?materia=xx").status_code == 422


def test_resumen_diario(cliente, org, monkeypatch):
    from app.services import correo
    enviados = []
    monkeypatch.setattr(correo, "enviar", lambda para, asunto, html, texto, adjuntos=None: enviados.append((para, asunto)))
    with SessionLocal() as db:
        nb.sincronizar_dof(db, HOY, dias=1, cliente=_cliente_falso({HOY}))
        p = nb.preferencias(db, org.org_id)
        p.materias, p.correo_diario = ["laboral"], True
        db.commit()
        assert nb.resumen_diario(db, HOY) == 1
        assert nb.resumen_diario(db, HOY) == 0  # una vez al día
    assert enviados[0][0] == ["admin1@org1.test"]
