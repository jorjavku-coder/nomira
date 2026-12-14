"""Reestructura por materias, etapa 1: catálogo (materias ↔ módulos muchos a muchos), elección del despacho,
sugerencia por lo que ya usa, página por materia, sitio público y panel. Las materias no se cobran ni abren rutas."""
from app import models as m
from app.services import materias as mt, modulos

from .test_evidencia import activar

M = "/api/materias"


def test_catalogo_consistente():
    for k, v in mt.MATERIAS.items():
        assert all(x in modulos.MODULOS and not modulos.MODULOS[x].get("nucleo") for x in v["modulos"]), k
    from app.services.agenda import base as ag, catalogo as pl
    assert set(ag.MATERIAS) == set(mt.MATERIAS)  # misma clave que ag_asuntos.materia: no se migra ningún dato
    for p in mt.PROCEDIMIENTOS:
        assert p["materia"] in mt.MATERIAS and p["fundamento"]
        assert all(e.get("plazo") is None or e["plazo"] in pl.POR_CLAVE for e in p["etapas"]), p["clave"]
    # un mismo módulo sirve a varias materias (muchos a muchos)
    assert sum("evidencia" in v["modulos"] for v in mt.MATERIAS.values()) >= 5


def test_sugeridas_eleccion_y_detalle(org, org2, plataforma):
    activar(plataforma, org, "afore")
    r = org.c.post("/api/agenda/asuntos", headers=org.h, json={"titulo": "Pérez vs. Empresa Ficticia", "materia": "laboral",
                                                                "jurisdiccion": "federal"})
    assert r.status_code in (200, 201), r.text
    d = org.c.get(M, headers=org.h).json()
    assert d["sugeridas"] and d["elegidas"][:1] == ["laboral"] and "seguridad_social" in d["elegidas"]
    lab = next(c for c in d["catalogo"] if c["clave"] == "laboral")
    assert lab["asuntos_activos"] == 1 and "nomina" in lab["modulos_activos"]
    # solo el administrador elige
    r = org.c.put(M, headers=org.h, json={"materias": ["mercantil", "laboral", "mercantil"]})
    assert r.status_code == 200 and r.json()["elegidas"] == ["mercantil", "laboral"]
    assert org.c.put(M, headers=org.h, json={"materias": ["inventada"]}).status_code == 422
    d = org.c.get(M, headers=org.h).json()
    assert d["elegidas"] == ["mercantil", "laboral"] and not d["sugeridas"]
    # quitar no borra
    org.c.put(M, headers=org.h, json={"materias": ["laboral"]})
    # la página de la materia: módulos (con estado), procedimientos con plazos, asuntos del despacho
    v = org.c.get(f"{M}/laboral", headers=org.h).json()
    assert v["asuntos"] and v["asuntos"][0]["titulo"].startswith("Pérez")
    jol = next(p for p in v["procedimientos"] if p["clave"] == "juicio_ordinario_laboral")
    assert next(e for e in jol["etapas"] if e["nombre"] == "Contestación")["plazo"]["dias"] == 15
    assert {x["clave"]: x["activo"] for x in v["modulos"]}["nomina"] is True
    assert org.c.get(f"{M}/no-existe", headers=org.h).status_code == 404
    # aislamiento: otro despacho no ve los asuntos ni la elección
    o2 = org2.c.get(f"{M}/laboral", headers=org2.h).json()
    assert o2["asuntos"] == []
    assert org2.c.get(M, headers=org2.h).json()["sugeridas"] is True  # no hereda la elección de otro despacho


def test_consulta_no_elige(org, db):
    u = m.Usuario(organizacion_id=org.org_id, email="consulta@materias.test", nombre="Consulta", rol="consulta",
                  hash_contrasena="x")
    db.add(u)
    db.commit()
    from app.security import crear_token
    h = {"Authorization": f"Bearer {crear_token(u.id, org.org_id, u.sesion_version or 0)}"}
    assert org.c.get(M, headers=h).status_code == 200
    assert org.c.put(M, headers=h, json={"materias": ["laboral"]}).status_code == 403


def test_publico_y_panel(cliente, org, plataforma):
    r = cliente.get("/api/publico/materias").json()
    assert any(x["clave"] == "laboral" and x["destacada"] for x in r["materias"])
    lab = cliente.get("/api/publico/materias/laboral").json()
    assert lab["procedimientos"] and "activo" not in lab["modulos"][0] and "asuntos" not in lab
    assert cliente.get("/api/publico/materias/xx").status_code == 404
    org.c.put(M, headers=org.h, json={"materias": ["laboral"]})
    p = plataforma.c.get("/api/plataforma/materias", headers=plataforma.h).json()
    assert next(x for x in p["materias"] if x["clave"] == "laboral")["despachos"] >= 1 and p["despachos_que_eligieron"] >= 1
    assert cliente.get("/api/plataforma/materias").status_code == 401


def test_enfoque_cinco_principales():
    """Menos es más: 5 materias principales (las de más asuntos en México) al frente; ninguna otra se borra."""
    cat = mt.catalogo()
    assert [c["clave"] for c in cat if c["destacada"]] == ["laboral", "familiar", "civil", "mercantil", "amparo"]
    assert [c["clave"] for c in cat[:5]] == list(mt.PRINCIPALES)  # van primero en el catálogo
    from app.services.agenda import base as ag
    assert len(cat) == 17 and set(ag.MATERIAS) == set(mt.MATERIAS)
    assert "afore" in mt.MATERIAS["laboral"]["modulos"]  # laboral incluye pensiones
