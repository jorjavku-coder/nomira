"""Registro de horas (cronómetro en el servidor, captura manual, cobrar al cliente) y reportes del despacho."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import models as m
from app.db import SessionLocal

from .test_agenda import A, ag, asunto  # noqa: F401
from .test_clientes import C, HOY, nuevo

T = "/api/tiempo"


def test_cronometro_en_servidor(org):
    r = org.c.post(f"{T}/iniciar", headers=org.h, json={"descripcion": "Redactar demanda", "tarifa_hora": "1200"})
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    assert r.json()["corriendo"] and r.json()["importe"] is None
    # sigue corriendo para otra «pestaña»: lo devuelve /activo; simulamos 90 minutos
    with SessionLocal() as s:
        x = s.get(m.TmRegistro, rid)
        x.inicio = datetime.now(timezone.utc) - timedelta(minutes=90)
        s.commit()
    act = org.c.get(f"{T}/activo", headers=org.h).json()
    assert act["activo"]["id"] == rid and act["activo"]["minutos"] >= 90 and act["ultima_tarifa"] == "1200.00"
    # iniciar otro detiene el primero
    r2 = org.c.post(f"{T}/iniciar", headers=org.h, json={"descripcion": "Llamada con cliente"}).json()
    lista = {x["id"]: x for x in org.c.get(T, headers=org.h).json()["registros"]}
    assert not lista[rid]["corriendo"] and lista[rid]["minutos"] == 90 and lista[rid]["importe"] == "1800.00"
    d = org.c.post(f"{T}/{r2['id']}/detener", headers=org.h).json()
    assert not d["corriendo"]
    assert org.c.get(f"{T}/activo", headers=org.h).json()["activo"] is None


def test_captura_cobro_y_bloqueo(org, plataforma):
    from .test_evidencia import activar
    activar(plataforma, org, "agenda")
    cli = nuevo(org)
    a = asunto(org, cr_cliente_id=cli["id"])
    hoy = HOY.isoformat()
    assert org.c.post(T, headers=org.h, json={"descripcion": "Futuro", "fecha": (HOY + timedelta(days=2)).isoformat(), "minutos": 30}).status_code == 422
    r1 = org.c.post(T, headers=org.h, json={"descripcion": "Audiencia", "fecha": hoy, "minutos": 120, "asunto_id": a["id"], "tarifa_hora": "1000"}).json()
    assert r1["cliente_id"] == cli["id"]  # toma el cliente del asunto
    r2 = org.c.post(T, headers=org.h, json={"descripcion": "Revisión", "fecha": hoy, "minutos": 45, "asunto_id": a["id"], "tarifa_hora": "1000"}).json()
    sin_tarifa = org.c.post(T, headers=org.h, json={"descripcion": "Sin tarifa", "fecha": hoy, "minutos": 10, "cliente_id": cli["id"]}).json()
    otro = nuevo(org, nombre="Otro Cliente Ficticio", email="otro@ejemplo.test")
    ajeno = org.c.post(T, headers=org.h, json={"descripcion": "Otro", "fecha": hoy, "minutos": 10, "cliente_id": otro["id"], "tarifa_hora": "500"}).json()
    assert org.c.post(f"{T}/cobrar", headers=org.h, json={"ids": [r1["id"], sin_tarifa["id"]]}).status_code == 422
    assert org.c.post(f"{T}/cobrar", headers=org.h, json={"ids": [r1["id"], ajeno["id"]]}).status_code == 422
    tot = org.c.get(T, headers=org.h).json()["totales"]
    assert tot["minutos_sin_cobrar"] == 185 and Decimal(tot["importe_sin_cobrar"]) == Decimal("2833.33")
    r = org.c.post(f"{T}/cobrar", headers=org.h, json={"ids": [r1["id"], r2["id"]]})
    assert r.status_code == 201, r.text
    assert r.json()["monto"] == "2750.00" and "2 h 45 min" in r.json()["concepto"]
    ficha = org.c.get(f"{C}/{cli['id']}", headers=org.h).json()
    cargo = next(x for x in ficha["cargos"] if x["id"] == r.json()["cargo_id"])
    assert cargo["monto"] == "2750.00" and cargo["relacionado"]["modulo"] == "agenda"
    # lo cobrado no se edita, no se borra y no se cobra dos veces
    assert org.c.put(f"{T}/{r1['id']}", headers=org.h, json={"descripcion": "Cambio"}).status_code == 409
    assert org.c.delete(f"{T}/{r1['id']}", headers=org.h).status_code == 409
    assert org.c.post(f"{T}/cobrar", headers=org.h, json={"ids": [r1["id"]]}).status_code == 409
    assert org.c.delete(f"{T}/{sin_tarifa['id']}", headers=org.h).json() == {"ok": True}


def test_permisos_y_aislamiento(org, org2):
    r = org.c.post(T, headers=org.h, json={"descripcion": "Del admin", "fecha": HOY.isoformat(), "minutos": 30}).json()
    analista = org.usuario("analista", "analista@org1.test")
    consulta = org.usuario("consulta", "consulta@org1.test")
    assert org.c.post(T, headers=consulta, json={"descripcion": "No", "fecha": HOY.isoformat(), "minutos": 5}).status_code == 403
    mio = org.c.post(T, headers=analista, json={"descripcion": "Del analista", "fecha": HOY.isoformat(), "minutos": 15}).json()
    # el analista ve solo lo suyo y no toca lo del admin; el admin ve todo
    assert [x["id"] for x in org.c.get(T, headers=analista).json()["registros"]] == [mio["id"]]
    assert org.c.delete(f"{T}/{r['id']}", headers=analista).status_code == 404
    assert {x["id"] for x in org.c.get(T, headers=org.h).json()["registros"]} == {r["id"], mio["id"]}
    # otro despacho no ve nada ni puede ligar clientes ajenos
    cli = nuevo(org)
    assert org2.c.get(T, headers=org2.h).json()["registros"] == []
    assert org2.c.post(T, headers=org2.h, json={"descripcion": "X", "fecha": HOY.isoformat(), "minutos": 5, "cliente_id": cli["id"]}).status_code == 422
    assert org2.c.post(f"{T}/{r['id']}/detener", headers=org2.h).status_code == 404
    # reportes: solo administrador
    assert org.c.get("/api/reportes/despacho", headers=analista).status_code == 403


def test_reporte_despacho(org, plataforma):
    from .test_evidencia import activar
    activar(plataforma, org, "agenda")
    cli = nuevo(org)
    a = asunto(org, cr_cliente_id=cli["id"], materia="familiar")
    org.c.post(T, headers=org.h, json={"descripcion": "Junta", "fecha": HOY.isoformat(), "minutos": 60, "asunto_id": a["id"], "tarifa_hora": "900"})
    g = org.c.post(f"{C}/{cli['id']}/cargos", headers=org.h, json={"concepto": "Honorarios divorcio", "monto": "10000", "vence": HOY.isoformat(),
                                                                      "relacionado": {"modulo": "agenda", "id": a["id"]}})
    assert g.status_code == 201, g.text
    cargo_id = g.json()["cargos"][0]["id"]
    assert org.c.post(f"{C}/{cli['id']}/pagos", headers=org.h, json={"monto": "4000", "fecha": HOY.isoformat(), "cargo_id": cargo_id}).status_code == 201
    r = org.c.get("/api/reportes/despacho", headers=org.h)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["resumen"]["cobrado"] == "4000.00" and d["resumen"]["por_cobrar"] == "6000.00"
    assert d["resumen"]["horas_sin_cobrar_minutos"] == 60 and d["resumen"]["horas_sin_cobrar_importe"] == "900.00"
    fam = next(x for x in d["por_materia"] if x["materia"] == "familiar")
    assert fam["cobrado"] == "4000.00" and fam["asuntos_activos"] == 1
    assert d["por_cliente"][0]["cliente"] == cli["nombre"] and d["por_cliente"][0]["por_cobrar"] == "6000.00"
    yo = next(x for x in d["por_abogado"] if x["minutos"] == 60)
    assert yo["importe_horas"] == "900.00" and yo["asuntos_activos"] >= 0
    assert len(d["meses"]) == 6 and d["meses"][-1]["cobrado"] == "4000.00"
    x = org.c.get("/api/reportes/despacho.xlsx", headers=org.h)
    assert x.status_code == 200 and x.content[:2] == b"PK"
    assert org.c.get("/api/reportes/despacho?desde=2026-05-01&hasta=2026-01-01", headers=org.h).status_code == 422
