"""Nomira Empresas: cuenta de tipo empresa (sin materias), planes por número de trabajadores con Recursos humanos,
Contratos y Finiquitos fijos, cotización propia y tope de trabajadores del plan contratado."""
from datetime import date, timedelta
from decimal import Decimal

from app import models as m
from app.db import SessionLocal
from app.services.comercial import base as cm

from .test_evidencia import activar
from .test_registro import A, DATOS, buzon, codigo  # noqa: F401  (fixture)


def publicar():
    with SessionLocal() as db:
        cm.asegurar_catalogo(db)
        cm.config(db).precios_publicos = "completos"
        db.commit()


def test_registro_como_empresa(cliente, buzon, db):  # noqa: F811
    datos = {**DATOS, "organizacion": "Comercializadora Ficticia SA de CV", "email": "rh@comercializadora.test", "modulos": [], "tipo": "empresa"}
    r = cliente.post(f"{A}/registro", json=datos)
    assert r.status_code == 200, r.text  # la empresa no elige materias
    s = cliente.post(f"{A}/registro/verificar", json={"reto": r.json()["reto"], "codigo": codigo(buzon)}).json()
    assert s["tipo"] == "empresa"
    assert {"rh", "contratos", "nomina", "agenda"} <= set(s["modulos"])  # su prueba trae lo de empresa
    assert not {"leads", "connect", "academia"} & set(s["modulos"])  # y nada de herramientas de despacho
    org = db.query(m.Organizacion).filter_by(nombre=datos["organizacion"]).one()
    assert org.tipo == "empresa" and org.modulos_prueba == ["rh", "contratos", "nomina"]
    h = {"Authorization": f"Bearer {s['token']}"}
    o = cliente.get("/api/organizacion", headers=h).json()
    assert o["tipo"] == "empresa" and o["trabajadores"] == {"usados": 0, "max": None, "plan": None}
    sol = db.query(m.Solicitud).filter_by(email=datos["email"]).one()
    assert "EMPRESA" in sol.mensaje
    # un despacho sigue igual: tiene que elegir materias y su tipo es «despacho»
    assert cliente.post(f"{A}/registro", json={**DATOS, "email": "otro@despacho.test", "modulos": []}).status_code == 422
    assert cliente.post(f"{A}/registro", json={**datos, "tipo": "gobierno"}).status_code == 422


def test_planes_y_cotizacion_de_empresa(cliente):
    publicar()
    cat = cliente.get("/api/precios").json()
    emp = {p["clave"]: p for p in cat["paquetes"] if p["segmento"] == "empresa"}
    assert [(k, p["precio_mensual"], p["max_trabajadores"], p["usuarios"]) for k, p in emp.items()] == \
        [("empresa_basica", "499.00", 10, 2), ("empresa", "990.00", 30, 3), ("empresa_plus", "1990.00", 80, 5)]
    assert all(p["modulos_fijos"] == ["rh", "contratos", "nomina"] for p in emp.values()) and emp["empresa"]["destacado"]
    p = emp["empresa"]
    r = cliente.post("/api/precios/calcular", json={"paquete_id": p["id"], "modulos": p["modulos_fijos"]}).json()
    assert r["paquete"]["max_trabajadores"] == 30 and Decimal(r["subtotal"]) == Decimal("990.00")
    assert "Hasta 30 trabajadores" in r["lineas"][0]["detalle"] and "Asistencias" in r["lineas"][0]["detalle"]
    # nada de módulos de despacho (prospectos, portal del cliente, Academia) en lo incluido ni en lo que se activa al pagar
    assert [x["clave"] for x in r["modulos"]] == ["rh", "contratos", "nomina", "agenda"]
    assert r["modulos"][0]["nombre"].startswith("Recursos humanos: personal, Asistencias")
    assert r["modulos"][-1]["nombre"].startswith("Juicios de la empresa")
    # un plan de despacho conserva su núcleo completo
    desp = next(x for x in cat["paquetes"] if x["clave"] == "despacho")
    rd = cliente.post("/api/precios/calcular", json={"paquete_id": desp["id"], "modulos": ["afore"]}).json()
    assert {"leads", "connect", "academia", "agenda"} <= {x["clave"] for x in rd["modulos"]}
    # un adicional (Evidencias) cuesta su precio de módulo, no el precio único de los planes de despacho
    r2 = cliente.post("/api/precios/calcular", json={"paquete_id": p["id"], "modulos": [*p["modulos_fijos"], "evidencia"]}).json()
    assert Decimal(r2["subtotal"]) == Decimal("990.00") + Decimal("199.00")
    # no se pueden quitar los módulos fijos
    assert cliente.post("/api/precios/calcular", json={"paquete_id": p["id"], "modulos": ["rh"]}).status_code == 422


def test_tope_de_trabajadores_del_plan(org, plataforma, db):
    activar(plataforma, org, "rh")
    o = db.get(m.Organizacion, 1)
    emp = org.c.get("/api/rh/resumen", headers=org.h).json()["empresas"][0]["id"]
    alta = lambda n: org.c.post("/api/rh/empleados", headers=org.h, json={"empresa_id": emp, "nombre": f"Trabajador EJEMPLO {n}",
                                                                      "fecha_ingreso": "2025-01-06", "salario_diario": "400"})
    # despacho: sin tope (lleva empresas cliente)
    assert alta(1).status_code in (200, 201)
    o.tipo = "empresa"
    db.add(m.CmAsignacion(organizacion_id=1, paquete="Empresa Básica", modulos=["rh"], usuarios=2, almacenamiento_gb=5, max_trabajadores=2,
                          periodicidad="mensual", monto=Decimal("578.84"), inicio=date.today(), renovacion=date.today() + timedelta(days=30),
                          estado="activa", origen="pago"))
    db.commit()
    assert alta(2).status_code in (200, 201)
    r = alta(3)
    assert r.status_code == 409 and "hasta 2 trabajadores" in r.json()["detail"]
    assert org.c.get("/api/organizacion", headers=org.h).json()["trabajadores"] == {"usados": 2, "max": 2, "plan": "Empresa Básica"}
