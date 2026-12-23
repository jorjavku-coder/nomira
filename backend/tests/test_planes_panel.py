"""Planes desde el panel: visibilidad pública, destacado, usos de IA y especialidades; enfoque en pensiones con vista previa.
Cambiar un plan nunca altera las condiciones de las suscripciones vigentes."""
from sqlalchemy import select

from app import models as m
from app.db import SessionLocal
from app.services.comercial import base as cm


def publicar():
    with SessionLocal() as db:
        cm.asegurar_catalogo(db)
        cm.config(db).precios_publicos = "completos"
        db.commit()


def _paquete(plataforma, clave):
    return next(p for p in plataforma.c.get("/api/plataforma/comercial/catalogo", headers=plataforma.h).json()["paquetes"] if p["clave"] == clave)


def _editar(plataforma, p, **cambios):
    cuerpo = {k: p[k] for k in ("nombre", "descripcion", "precio_mensual", "modulos_incluidos", "usuarios", "almacenamiento_gb", "ciclo", "orden")}
    return plataforma.c.patch(f"/api/plataforma/comercial/paquetes/{p['id']}", headers=plataforma.h, json={**cuerpo, **cambios})


def test_ocultar_plan_de_la_pagina_publica_sin_dejar_de_venderlo(plataforma, cliente):
    publicar()
    medio = _paquete(plataforma, "medio")
    assert medio["visible_publico"] and medio["estado"] == "activo"
    r = _editar(plataforma, medio, visible_publico=False, destacado=True, ia_usos=500, especialidades=["pensiones", "laboral"])
    assert r.status_code == 200, r.text
    x = r.json()
    assert not x["visible_publico"] and x["destacado"] and x["ia_usos"] == 500 and x["especialidades"] == ["seguridad_social", "laboral"]  # «pensiones» es sinónimo
    publicos = cliente.get("/api/precios").json()["paquetes"]
    assert "medio" not in {p["clave"] for p in publicos}
    # no se puede calcular en línea un plan oculto, pero sigue activo para cotizaciones del equipo
    assert cliente.post("/api/precios/calcular", json={"paquete_id": medio["id"]}).status_code == 422
    assert _paquete(plataforma, "medio")["estado"] == "activo"
    # -1 regresa los usos de IA al cálculo por tamaño
    assert _editar(plataforma, _paquete(plataforma, "medio"), ia_usos=-1).json()["ia_usos"] is None
    assert _editar(plataforma, medio, especialidades=["x"]).status_code == 422


def test_usos_ia_pactados_no_cambian_al_editar_el_plan(org, db):
    from app.services.asistente.base import incluidos_del_plan
    from app.services import suscripciones as sus
    hoy = sus.hoy()
    db.add(m.CmAsignacion(organizacion_id=org.org_id, paquete="Despacho", modulos=[], usuarios=5, almacenamiento_gb=15, ia_usos=180,
                          periodicidad="mensual", monto=1090, inicio=hoy, renovacion=hoy, estado="activa", origen="pago"))
    db.commit()
    assert incluidos_del_plan(db, org.org_id) == 180
    cm.asegurar_catalogo(db)
    db.scalar(select(m.CmPaquete).where(m.CmPaquete.clave == "despacho")).ia_usos = 20
    db.commit()
    assert incluidos_del_plan(db, org.org_id) == 180  # lo pactado se respeta


def test_modulos_en_precios_siguen_al_administrador(plataforma, cliente):
    publicar()
    claves = {x["clave"] for x in cliente.get("/api/precios").json()["modulos"]}
    assert {"escrituracion", "afore"} <= claves  # hoy: todo lo que se vende es visible
    plataforma.c.patch("/api/plataforma/modulos/escrituracion", headers=plataforma.h, json={"visible_precios": False})
    datos = cliente.get("/api/precios").json()
    assert "escrituracion" not in {x["clave"] for x in datos["modulos"]}
    pid = next(p["id"] for p in datos["paquetes"] if p["clave"] == "despacho")
    assert cliente.post("/api/precios/calcular", json={"paquete_id": pid, "modulos": ["escrituracion"]}).status_code == 422


def test_enfoque_pensiones_vista_previa_y_aplicar(plataforma, cliente, db):
    publicar()
    vista = plataforma.c.get("/api/plataforma/modulos/enfoque-pensiones", headers=plataforma.h).json()
    planes = {x["clave"]: x for x in vista["planes"]}
    assert planes["independiente"]["cambios"]["visible_publico"] == [True, False]
    assert planes["despacho"]["cambios"]["nombre"] == ["Despacho", "Despacho Pensiones"]
    assert "independiente_pensiones" in planes  # especialidades
    mods = {x["clave"]: x for x in vista["modulos"]}
    esp = {x["clave"]: x for x in vista["especialidades"]}
    assert esp["laboral"]["cambios"]["visible_home"] == [True, False] and "seguridad_social" not in esp
    assert "visible_precios" not in mods["rh"]["cambios"]  # RH se vende a empresas (Nomira Empresas): sigue en precios
    assert not any(c.startswith("empresa") for c in planes)  # ni toca los planes de empresa
    assert "nomina" not in mods  # Recibos ISSEMyM se queda visible: es de pensiones
    # la vista previa no guarda nada
    assert len(cliente.get("/api/precios").json()["paquetes"]) == 10  # 7 de despacho + 3 de empresa
    precios_antes = {p.clave: p.precio_mensual for p in db.scalars(select(m.CmPaquete))}
    r = plataforma.c.post("/api/plataforma/modulos/enfoque-pensiones", headers=plataforma.h)
    assert r.status_code == 200, r.text
    assert r.json()["pendiente"] == {"modulos": [], "planes": [], "especialidades": []}
    home = {m["clave"] for m in cliente.get("/api/publico/materias").json()["materias"] if m["visible_home"]}
    assert home == {"seguridad_social"}  # el home queda solo con pensiones
    pub = cliente.get("/api/precios").json()
    assert [(p["nombre"], p["precio_mensual"]) for p in pub["paquetes"] if p["segmento"] != "empresa"] == \
        [("Independiente Pensiones", "379.00"), ("Despacho Pensiones", "1090.00")]
    assert [p["clave"] for p in pub["paquetes"] if p["segmento"] == "empresa"] == ["empresa_basica", "empresa", "empresa_plus"]
    assert next(p for p in pub["paquetes"] if p["clave"] == "despacho")["destacado"]
    claves = {x["clave"] for x in pub["modulos"]}
    assert "afore" in claves and "rh" in claves and "escrituracion" not in claves
    assert "nomina" in claves  # va fija en Independiente Pensiones: se muestra como incluida, no se vende suelta
    ip = next(p for p in pub["paquetes"] if p["clave"] == "independiente_pensiones")
    assert cliente.post("/api/precios/calcular", json={"paquete_id": ip["id"], "modulos": ip["modulos_fijos"]}).status_code == 200
    db.expire_all()
    assert {p.clave: p.precio_mensual for p in db.scalars(select(m.CmPaquete))} == precios_antes  # precios intactos
    assert all(p.estado == "activo" for p in db.scalars(select(m.CmPaquete)))  # se pueden seguir cotizando
    # la contratación de módulos ocultos queda cerrada para nuevos, pero quien ya tiene Nómina la conserva
    assert db.get(m.PlModulo, "escrituracion").datos["disponible_contratacion"] is False
    assert db.get(m.PlModulo, "rh").datos.get("disponible_contratacion", True) is not False  # las empresas lo siguen contratando


def test_enfoque_solo_superadministrador(plataforma, cliente, db):
    from app.security import hash_contrasena
    db.add(m.AdminPlataforma(email="soporte2@nomira.test", nombre="Soporte", hash_contrasena=hash_contrasena("Soporte-Seguro-1234"), rol="soporte"))
    db.commit()
    t = cliente.post("/api/plataforma/login", json={"email": "soporte2@nomira.test", "contrasena": "Soporte-Seguro-1234"}).json()["token"]
    h = {"Authorization": f"Bearer {t}"}
    assert cliente.get("/api/plataforma/modulos/enfoque-pensiones", headers=h).status_code == 200
    assert cliente.post("/api/plataforma/modulos/enfoque-pensiones", headers=h).status_code == 403
