"""Biblioteca de catálogos de referencia: se agregan como borrador, una sola vez por despacho."""


def test_biblioteca_agrega_borrador_para_revisar(org):
    lista = org.c.get("/api/catalogos/biblioteca", headers=org.h).json()
    b = next(x for x in lista if x["id"] == "edomex-gobierno")
    assert b["claves"] == 124 and b["ya_agregado"] is False
    r = org.c.post("/api/catalogos/biblioteca/edomex-gobierno", headers=org.h)
    assert r.status_code == 201, r.text
    v = r.json()
    assert v["estado"] == "borrador" and v["origen"] == "biblioteca" and len(v["entradas"]) == 124
    assert any(e["clave"] == "0102" for e in v["entradas"])
    assert org.c.post("/api/catalogos/biblioteca/edomex-gobierno", headers=org.h).status_code == 409
    assert org.c.get("/api/catalogos/biblioteca", headers=org.h).json()[0]["ya_agregado"] is True
    assert org.c.post("/api/catalogos/biblioteca/no-existe", headers=org.h).status_code == 404
