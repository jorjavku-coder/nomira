"""Calendario de cumplimiento (módulo «rh»): qué obligaciones aplican según el perfil, fechas con su fundamento,
días inhábiles, renovaciones cada N años, evidencias, obligaciones propias, aislamiento y avisos sin duplicar."""
from datetime import date

import pymupdf
import pytest

from app import models as m
from app.routers import cumplimiento as router_cu
from app.services import push
from app.services.rh import cumplimiento as cu

from .test_evidencia import activar

C = "/api/rh/cumplimiento"
HOY = date(2026, 12, 22)


@pytest.fixture
def rh(org, plataforma, monkeypatch):
    monkeypatch.setattr(router_cu, "_hoy", lambda: HOY)
    activar(plataforma, org, "rh")
    return org


def pdf():
    d = pymupdf.open()
    d.new_page().insert_text((50, 72), "Acuse EJEMPLO")
    return d.tobytes()


def tareas(o, empresa=None):
    r = o.c.get(C + (f"?empresa={empresa}" if empresa else ""), headers=o.h)
    assert r.status_code == 200, r.text
    return r.json()


def por_clave(cal, clave):
    return sorted((t for t in cal["tareas"] if t["clave"] == clave), key=lambda t: t["vence"])


def perfil(o, eid, **kw):
    datos = {"trabajadores": 60, "tipo_persona": "moral", "servicios_especializados": True, "repse_fecha": "2024-03-10", **kw}
    r = o.c.put(f"{C}/perfil/{eid}", headers=o.h, json=datos)
    assert r.status_code == 200, r.text


def test_modulo_y_perfil_minimo(org, plataforma, monkeypatch):
    monkeypatch.setattr(router_cu, "_hoy", lambda: HOY)
    assert org.c.get(C, headers=org.h).status_code == 403  # va con Recursos humanos
    activar(plataforma, org, "rh")
    cal = tareas(org)
    assert cal["empresa"]["propia"] is True and cal["perfil"]["trabajadores"] == 0 and not cal["perfil"]["configurado"]
    # sin trabajadores solo aplica el aviso de privacidad
    assert {t["clave"] for t in cal["tareas"]} == {"aviso_privacidad"}
    t = cal["tareas"][0]
    assert "LFPDPPP" in t["fundamento"] and t["autoridad"].startswith("Secretaría Anticorrupción")
    assert t["estado"] == "revisar" and cal["resumen"]["revisar"] == 1  # ya es obligatoria: se revisa, no «vence hoy»
    assert any(a["clave"] == "nom035_evaluacion" and not a["aplica"] and "16" in a["motivo"] for a in cal["aplicables"])


def test_fechas_con_fundamento_e_inhabiles(rh):
    eid = tareas(rh)["empresa"]["id"]
    perfil(rh, eid)
    cal = tareas(rh)
    v = lambda clave: [t["vence"] for t in por_clave(cal, clave)]
    assert v("jornada") == ["2026-12-31", "2027-12-31"]  # 46 h desde 2027 y 44 h desde 2028
    assert "46 horas" in por_clave(cal, "jornada")[0]["titulo"] and "44 horas" in por_clave(cal, "jornada")[1]["titulo"]
    assert v("registro_jornada") == ["2026-12-31"]
    assert v("aguinaldo") == ["2027-12-19"]  # «antes del 20 de diciembre»
    assert v("ptu") == ["2027-05-30"]  # persona moral
    assert v("prima_riesgo") == ["2027-03-01"]  # 28 de febrero de 2027 es domingo: siguiente día hábil
    assert v("icsoe")[:3] == ["2027-01-18", "2027-05-17", "2027-09-17"]  # 17 de enero de 2027 es domingo
    assert por_clave(cal, "icsoe")[0]["titulo"].endswith("3er cuatrimestre de 2026")
    assert v("repse") == ["2027-03-10"]  # registrado en 2024: renueva a los tres años
    assert v("nom035_evaluacion") == ["2026-12-22"]  # nunca se ha hecho: ya toca
    assert v("comision_recorrido")[:2] == ["2026-12-31", "2027-03-31"]
    assert por_clave(cal, "nom035_evaluacion")[0]["estado"] == "por_vencer"
    assert all(t["fundamento"] for t in cal["tareas"])
    # sin fechas pasadas inventadas (el aguinaldo de 2026 ya venció antes de dar de alta la empresa)
    assert not any(t["vence"] < "2026-12-22" for t in cal["tareas"])
    # persona física: la PTU vence el 29 de junio; la de persona moral desaparece (no tenía trabajo encima)
    perfil(rh, eid, tipo_persona="fisica")
    assert [t["vence"] for t in por_clave(tareas(rh), "ptu")] == ["2027-06-29"]


def test_umbrales_por_tamano():
    p = lambda n, **kw: cu.Perfil(trabajadores=n, **kw)
    ap = lambda pf: {a["clave"] for a in cu.aplicables(pf) if a["aplica"]}
    assert "prima_riesgo" not in ap(p(9)) and "prima_riesgo" in ap(p(10))  # opcional con menos de 10 (art. 72 LSS)
    assert "nom035_evaluacion" not in ap(p(15)) and "nom035_evaluacion" in ap(p(16))
    assert "icsoe" not in ap(p(5)) and "icsoe" in ap(p(5, servicios_especializados=True))
    assert "repse" not in ap(p(5, servicios_especializados=True))  # sin fecha de registro no se inventa
    assert ap(p(0)) == {"aviso_privacidad"}


def test_cumplir_genera_la_siguiente_y_evidencias(rh, org2, plataforma):
    eid = tareas(rh)["empresa"]["id"]
    perfil(rh, eid)
    ev = por_clave(tareas(rh), "nom035_evaluacion")[0]
    # evidencia
    r = rh.c.post(f"{C}/tareas/{ev['id']}/evidencias", headers=rh.h, files={"archivo": ("informe.pdf", pdf(), "application/pdf")})
    assert r.status_code == 201, r.text
    evid = r.json()["id"]
    assert rh.c.post(f"{C}/tareas/{ev['id']}/evidencias", headers=rh.h, files={"archivo": ("x.exe", b"MZ...", "application/octet-stream")}).status_code == 422
    assert rh.c.get(f"{C}/evidencias/{evid}", headers=rh.h).content.startswith(b"%PDF")
    # otra organización no ve ni toca nada
    activar(plataforma, org2, "rh")
    assert org2.c.get(f"{C}/evidencias/{evid}", headers=org2.h).status_code == 404
    assert org2.c.put(f"{C}/tareas/{ev['id']}", headers=org2.h, json={"estado": "cumplida"}).status_code == 404
    assert org2.c.get(f"{C}?empresa={eid}", headers=org2.h).status_code == 404
    # cumplida: la siguiente identificación de la NOM-035 se programa a dos años
    assert rh.c.put(f"{C}/tareas/{ev['id']}", headers=rh.h, json={"estado": "cumplida", "cumplida_en": "2027-01-01"}).status_code == 422  # futura
    assert rh.c.put(f"{C}/tareas/{ev['id']}", headers=rh.h, json={"estado": "cumplida", "cumplida_en": "2026-12-20",
                                                                   "nota": "Guía III aplicada"}).status_code == 200
    lista = por_clave(tareas(rh), "nom035_evaluacion")
    assert [(t["vence"], t["estado"]) for t in lista] == [("2026-12-22", "cumplida"), ("2028-12-20", "pendiente")]
    assert lista[0]["evidencias"][0]["nombre"] == "informe.pdf" and lista[0]["nota"] == "Guía III aplicada"
    # REPSE cumplido: la siguiente renovación cuenta desde el vencimiento, no desde el trámite
    rep = por_clave(tareas(rh), "repse")[0]
    rh.c.put(f"{C}/tareas/{rep['id']}", headers=rh.h, json={"estado": "cumplida", "cumplida_en": "2026-12-21"})
    assert [t["vence"] for t in por_clave(tareas(rh), "repse")] == ["2027-03-10", "2030-03-10"]
    # bajar a 10 trabajadores no borra lo que ya tiene trabajo encima
    perfil(rh, eid, trabajadores=10)
    assert [t["estado"] for t in por_clave(tareas(rh), "nom035_evaluacion")] == ["cumplida"]
    assert rh.c.delete(f"{C}/evidencias/{evid}", headers=rh.h).status_code == 200


def test_perfil_recalcula_y_empresa_cliente(rh):
    cli = rh.c.post("/api/rh/empresas", headers=rh.h, json={"nombre": "Comercializadora Cliente EJEMPLO", "periodicidad": "quincenal"}).json()
    perfil(rh, cli["id"], trabajadores=20, servicios_especializados=False, repse_fecha=None, nom035_ultima="2025-06-01")
    cal = tareas(rh, cli["id"])
    assert cal["empresa"]["nombre"].startswith("Comercializadora") and not por_clave(cal, "icsoe")
    assert [t["vence"] for t in por_clave(cal, "nom035_evaluacion")] == ["2027-06-01"]
    perfil(rh, cli["id"], trabajadores=20, servicios_especializados=False, repse_fecha=None, nom035_ultima="2025-02-01")
    assert [t["vence"] for t in por_clave(tareas(rh, cli["id"]), "nom035_evaluacion")] == ["2027-02-01"]  # se recalcula
    assert rh.c.put(f"{C}/perfil/{cli['id']}", headers=rh.h, json={"trabajadores": 5, "nom035_ultima": "2027-05-01"}).status_code == 422


def test_obligaciones_propias(rh):
    eid = tareas(rh)["empresa"]["id"]
    r = rh.c.post(f"{C}/propias", headers=rh.h, json={"empresa_id": eid, "titulo": "Renovar licencia de funcionamiento",
                                                      "repeticion": "trimestral", "primera_fecha": "2027-01-15"})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    propias = por_clave(tareas(rh), f"p{pid}")
    assert [t["vence"] for t in propias][:3] == ["2027-01-15", "2027-04-15", "2027-07-15"] and propias[0]["propia"]
    rh.c.put(f"{C}/tareas/{propias[1]['id']}", headers=rh.h, json={"nota": "Cotizar gestor"})
    assert rh.c.delete(f"{C}/propias/{pid}", headers=rh.h).status_code == 200
    quedan = por_clave(tareas(rh), f"p{pid}")
    assert [t["nota"] for t in quedan] == ["Cotizar gestor"]  # solo se conserva la que tenía trabajo


def test_avisos_una_vez_por_umbral(rh, db, monkeypatch):
    eid = tareas(rh)["empresa"]["id"]
    perfil(rh, eid)
    enviados = []
    monkeypatch.setattr(push, "enviar", lambda db_, uid, titulo, cuerpo, url="/inicio", etiqueta=None: enviados.append((uid, cuerpo)) or 1)
    n = cu.avisos(db, HOY)
    assert n >= 3 and all(uid == rh.usuario_id for uid, _ in enviados)
    textos = " | ".join(c for _, c in enviados)
    assert "vence hoy" in textos and "vence en 9 días" in textos  # NOM-035 hoy; jornada y registro el 31 de diciembre
    assert "Ley Silla" not in textos and "Aviso de privacidad" not in textos  # las «por revisar» no mandan avisos
    enviados.clear()
    assert cu.avisos(db, HOY) == 0 and not enviados  # mismo umbral: no se repite
    assert cu.avisos(db, date(2026, 12, 23)) >= 1 and any("venció" in c for _, c in enviados)
