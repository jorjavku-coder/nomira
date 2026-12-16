"""Especialidades configurables desde el panel y especialidad principal del despacho (parte 4)."""
from app import models as m
from app.services import materias as mt

M = "/api/materias"


def test_valores_iniciales_de_pensiones():
    cfg = mt.config(None)["seguridad_social"]
    assert cfg["nombre"] == "Pensiones y seguridad social" and cfg["habilitada"]
    assert "afore" in cfg["modulos"] and "/calculadora-pension-imss" in cfg["calculadoras"]
    assert cfg["documentos"] and cfg["checklist"] and cfg["fuentes"]


def test_editar_especialidad_desde_el_panel(plataforma, org, db):
    r = plataforma.c.patch("/api/plataforma/materias/seguridad_social", headers=plataforma.h,
                           json={"nombre": "Pensiones ISSEMyM e IMSS", "documentos": ["INE", " ", "CURP"], "destacada": True, "orden": 1})
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["nombre"] == "Pensiones ISSEMyM e IMSS" and x["documentos"] == ["INE", "CURP"] and x["destacada"] and x["orden"] == 1
    assert db.get(m.PlEspecialidad, "seguridad_social").actualizado_por == "dueno@nomira.test"
    # el despacho la ve con el nombre nuevo y primero
    cat = org.c.get(M, headers=org.h).json()["catalogo"]
    assert cat[0]["clave"] == "seguridad_social" and cat[0]["nombre"] == "Pensiones ISSEMyM e IMSS"
    assert org.c.get(f"{M}/seguridad_social", headers=org.h).json()["documentos"] == ["INE", "CURP"]
    # validaciones
    assert plataforma.c.patch("/api/plataforma/materias/seguridad_social", headers=plataforma.h, json={"modulos": ["x"]}).status_code == 422
    assert plataforma.c.patch("/api/plataforma/materias/seguridad_social", headers=plataforma.h, json={"calculadoras": ["http://x"]}).status_code == 422
    assert plataforma.c.patch("/api/plataforma/materias/nada", headers=plataforma.h, json={"orden": 2}).status_code == 404


def test_deshabilitar_no_borra_la_eleccion(plataforma, org, cliente):
    assert org.c.put(M, headers=org.h, json={"materias": ["familiar", "laboral"]}).status_code == 200
    plataforma.c.patch("/api/plataforma/materias/familiar", headers=plataforma.h, json={"habilitada": False})
    d = org.c.get(M, headers=org.h).json()
    assert "familiar" in d["elegidas"]  # quien ya la tenía la conserva
    assert org.c.put(M, headers=org.h, json={"materias": ["familiar", "laboral"]}).status_code == 200
    # nadie nuevo la puede elegir y el sitio no la muestra
    assert org.c.put(M, headers=org.h, json={"materias": ["laboral"]}).status_code == 200
    assert org.c.put(M, headers=org.h, json={"materias": ["familiar"]}).status_code == 422
    assert "familiar" not in {c["clave"] for c in cliente.get("/api/publico/materias").json()["materias"]}
    assert cliente.get("/api/publico/materias/familiar").status_code == 404


def test_especialidad_principal_ordena_las_materias(plataforma, org):
    org.c.put(M, headers=org.h, json={"materias": ["laboral", "civil"]})
    r = plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/especialidad", headers=plataforma.h, json={"especialidad": "seguridad_social"})
    assert r.status_code == 200, r.text
    d = org.c.get(M, headers=org.h).json()
    assert d["principal"] == "seguridad_social" and d["elegidas"][0] == "seguridad_social"
    assert org.c.get("/api/organizacion", headers=org.h).json()["especialidad_principal"] == "seguridad_social"
    acc = plataforma.c.get(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos", headers=plataforma.h).json()
    assert acc["especialidad_principal"] == "seguridad_social"
    assert any(h["accion"] == "especialidad_principal_cambiada" for h in acc["historial"])
    assert plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/especialidad", headers=plataforma.h,
                              json={"especialidad": "astrologia"}).status_code == 422
    plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/especialidad", headers=plataforma.h, json={"especialidad": None})
    assert org.c.get(M, headers=org.h).json()["elegidas"] == ["laboral", "civil"]


def test_pensiones_es_sinonimo_de_seguridad_social(plataforma):
    r = plataforma.c.patch("/api/plataforma/modulos/afore", headers=plataforma.h, json={"especialidades": ["pensiones", "laboral"]})
    assert r.json()["especialidades"] == ["seguridad_social", "laboral"]


def test_solo_superadministrador_edita_especialidades(plataforma, cliente, db):
    from app.security import hash_contrasena
    db.add(m.AdminPlataforma(email="sop3@nomira.test", nombre="S", hash_contrasena=hash_contrasena("Soporte-Seguro-1234"), rol="soporte"))
    db.commit()
    t = cliente.post("/api/plataforma/login", json={"email": "sop3@nomira.test", "contrasena": "Soporte-Seguro-1234"}).json()["token"]
    h = {"Authorization": f"Bearer {t}"}
    assert cliente.get("/api/plataforma/materias", headers=h).json()["puede_editar"] is False
    assert cliente.patch("/api/plataforma/materias/laboral", headers=h, json={"orden": 3}).status_code == 403
