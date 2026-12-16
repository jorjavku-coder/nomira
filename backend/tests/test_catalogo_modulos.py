"""Administrador de módulos: catálogo central, estados y acceso por despacho. Nada de esto borra datos."""
from sqlalchemy import func, select

from app import models as m
from app.services import catalogo


def _mod(plataforma, clave):
    r = plataforma.c.get("/api/plataforma/modulos", headers=plataforma.h)
    assert r.status_code == 200, r.text
    return next(x for x in r.json()["modulos"] if x["clave"] == clave)


def test_inventario_completo_y_valores_iniciales(plataforma):
    r = plataforma.c.get("/api/plataforma/modulos", headers=plataforma.h).json()
    claves = {x["clave"] for x in r["modulos"]}
    from app.services.modulos import MODULOS
    assert set(MODULOS) <= claves  # ningún módulo contratable queda fuera del catálogo
    assert {"asistente", "tesis", "novedades", "tiempo", "reportes", "conector_claude", "mi_pension", "calculadoras"} <= claves
    afore = next(x for x in r["modulos"] if x["clave"] == "afore")
    assert afore["estado"] == "activo" and afore["visible_home"] and "seguridad_social" in afore["especialidades"]
    nomina = next(x for x in r["modulos"] if x["clave"] == "nomina")
    # valores iniciales = lo que el sitio muestra hoy; el enfoque en pensiones se aplica con su botón (test_planes_panel)
    assert nomina["visible_precios"] and nomina["disponible_contratacion"] and nomina["estado"] == "activo"
    assert next(x for x in r["modulos"] if x["clave"] == "psicometria")["visible_precios"] is False


def test_editar_modulo_guarda_en_bd_y_queda_en_historial(plataforma, db):
    r = plataforma.c.patch("/api/plataforma/modulos/afore", headers=plataforma.h,
                           json={"nombre": "Pensiones ISSEMyM, IMSS y AFORE", "beneficios": ["Menos llamadas", " "], "orden": 1,
                                 "visible_precios": False})
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["nombre"] == "Pensiones ISSEMyM, IMSS y AFORE" and x["beneficios"] == ["Menos llamadas"] and x["orden"] == 1
    assert x["actualizado_por"] == "dueno@nomira.test" and x["personalizado"]
    assert db.get(m.PlModulo, "afore").datos["visible_precios"] is False
    h = plataforma.c.get("/api/plataforma/modulos/afore/historial", headers=plataforma.h).json()
    assert h[0]["accion"] == "catalogo_modulo_cambiado" and "nombre" in h[0]["detalle"]["cambios"]
    # validaciones
    assert plataforma.c.patch("/api/plataforma/modulos/afore", headers=plataforma.h, json={"estado": "borrado"}).status_code == 422
    assert plataforma.c.patch("/api/plataforma/modulos/afore", headers=plataforma.h, json={"especialidades": ["x"]}).status_code == 422
    assert plataforma.c.patch("/api/plataforma/modulos/clientes", headers=plataforma.h, json={"estado": "deshabilitado"}).status_code == 409
    assert plataforma.c.patch("/api/plataforma/modulos/nada", headers=plataforma.h, json={"orden": 1}).status_code == 404


def test_solo_el_superadministrador_edita(plataforma, cliente, db):
    from app.security import hash_contrasena
    db.add(m.AdminPlataforma(email="soporte@nomira.test", nombre="Soporte", hash_contrasena=hash_contrasena("Soporte-Seguro-1234"),
                             rol="soporte"))
    db.commit()
    t = cliente.post("/api/plataforma/login", json={"email": "soporte@nomira.test", "contrasena": "Soporte-Seguro-1234"}).json()["token"]
    h = {"Authorization": f"Bearer {t}"}
    assert cliente.get("/api/plataforma/modulos", headers=h).json()["puede_editar"] is False
    assert cliente.patch("/api/plataforma/modulos/afore", headers=h, json={"orden": 3}).status_code == 403


def test_deshabilitar_apaga_sin_borrar_y_se_recupera(org, plataforma, db):
    # Nómina (contratado por defecto) funciona
    assert "nomina" in org.c.get("/api/auth/yo", headers=org.h).json()["modulos"]
    filas_antes = db.scalar(select(func.count()).select_from(m.Expediente))
    org.expediente()
    plataforma.c.patch("/api/plataforma/modulos/nomina", headers=plataforma.h, json={"estado": "deshabilitado"})
    yo = org.c.get("/api/auth/yo", headers=org.h).json()
    assert "nomina" not in yo["modulos"]
    assert org.c.get("/api/expedientes", headers=org.h).status_code == 403
    db.expire_all()
    assert db.scalar(select(func.count()).select_from(m.Expediente)) == filas_antes + 1  # los datos siguen ahí
    plataforma.c.patch("/api/plataforma/modulos/nomina", headers=plataforma.h, json={"estado": "activo"})
    assert org.c.get("/api/expedientes", headers=org.h).status_code == 200


def test_funcion_incluida_deshabilitada_y_por_despacho(org, org2, plataforma):
    assert org.c.get("/api/reportes/despacho", headers=org.h).status_code != 403
    plataforma.c.patch("/api/plataforma/modulos/reportes", headers=plataforma.h, json={"estado": "deshabilitado"})
    assert org.c.get("/api/reportes/despacho", headers=org.h).status_code == 403
    assert "reportes" in org.c.get("/api/auth/yo", headers=org.h).json()["funciones_apagadas"]
    plataforma.c.patch("/api/plataforma/modulos/reportes", headers=plataforma.h, json={"estado": "activo"})
    # apagarlo solo para el despacho 1
    r = plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos/reportes", headers=plataforma.h,
                           json={"habilitado": False})
    assert r.status_code == 200, r.text
    assert org.c.get("/api/reportes/despacho", headers=org.h).status_code == 403
    assert org2.c.get("/api/reportes/despacho", headers=org2.h).status_code != 403
    # clientes no se puede apagar
    assert plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos/clientes", headers=plataforma.h,
                              json={"habilitado": False}).status_code == 409


def test_beta_solo_para_despachos_seleccionados(org, org2, plataforma):
    for o in (org, org2):
        plataforma.c.patch(f"/api/plataforma/clientes/{o.org_id}/modulos/evidencia", headers=plataforma.h, json={"contratado": True})
    plataforma.c.patch("/api/plataforma/modulos/evidencia", headers=plataforma.h, json={"estado": "beta"})
    assert "evidencia" not in org.c.get("/api/auth/yo", headers=org.h).json()["modulos"]
    r = plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos/evidencia", headers=plataforma.h, json={"beta": True})
    assert r.status_code == 200, r.text
    assert "evidencia" in org.c.get("/api/auth/yo", headers=org.h).json()["modulos"]
    assert "evidencia" not in org2.c.get("/api/auth/yo", headers=org2.h).json()["modulos"]
    acc = plataforma.c.get(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos", headers=plataforma.h).json()
    assert any(h["accion"] == "modulo_acceso_cambiado" for h in acc["historial"])
    ev = next(x for x in acc["modulos"] if x["clave"] == "evidencia")
    assert ev["beta"] and ev["activo"] and ev["estado_modulo"] == "beta"


def test_vencimiento_de_acceso(org, plataforma):
    plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/modulos/evidencia", headers=plataforma.h, json={"contratado": True})
    assert "evidencia" in org.c.get("/api/auth/yo", headers=org.h).json()["modulos"]
    plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos/evidencia", headers=plataforma.h, json={"vence": "2020-01-01"})
    assert "evidencia" not in org.c.get("/api/auth/yo", headers=org.h).json()["modulos"]
    plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos/evidencia", headers=plataforma.h, json={"vence": ""})
    assert "evidencia" in org.c.get("/api/auth/yo", headers=org.h).json()["modulos"]
    assert plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/acceso-modulos/evidencia", headers=plataforma.h,
                              json={"vence": "mañana"}).status_code == 422


def test_pausado_o_sin_venta_no_se_contrata_ni_en_el_registro(org, plataforma, cliente):
    plataforma.c.patch("/api/plataforma/modulos/evidencia", headers=plataforma.h, json={"estado": "pausado"})
    r = org.c.post("/api/organizacion/modulos/evidencia/contratar", headers=org.h)
    assert r.status_code == 409
    plataforma.c.patch("/api/plataforma/modulos/evidencia", headers=plataforma.h, json={"estado": "activo", "disponible_contratacion": False})
    assert org.c.post("/api/organizacion/modulos/evidencia/contratar", headers=org.h).status_code == 409
    from app.db import SessionLocal
    from app.services import modulos
    with SessionLocal() as s:
        assert "evidencia" not in modulos.en_venta(s)
        assert "afore" in modulos.en_venta(s)
    # el superadministrador sí puede asignarlo a mano
    assert plataforma.c.patch(f"/api/plataforma/clientes/{org.org_id}/modulos/evidencia", headers=plataforma.h,
                              json={"contratado": True}).status_code == 200


def test_valores_iniciales_cubren_todo_el_inventario():
    for clave, x in catalogo.INICIAL.items():
        assert x["estado"] in catalogo.ESTADOS
        assert x["categoria"] in catalogo.CATEGORIAS
        assert set(x["especialidades"]) <= set(catalogo.ESPECIALIDADES)
