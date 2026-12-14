"""Precios de lanzamiento (dic 2026): núcleo incluido sin costo, especialidades, planes con especialidades fijas,
adicional de $299 en planes de despacho, escrituración $490 en cualquier plan y usuario adicional $99."""
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app import models as m
from app.services.comercial import base as cm


@pytest.fixture
def cat(db):
    cm.asegurar_catalogo(db)
    db.commit()
    return {p.clave: p for p in db.scalars(select(m.CmPaquete))}


def calc(db, paq, modulos, **kw):
    return cm.calcular(db, {"paquete_id": paq.id, "modulos": modulos, "periodicidad": "mensual", **kw})


def mensual(c) -> Decimal:
    return sum(Decimal(x["importe"]) for x in c["lineas"] if x["tipo"] == "recurrente")


def test_independiente_con_afore_incluye_nucleo_sin_costo(db, cat):
    c = calc(db, cat["independiente"], ["afore", "agenda"])
    assert mensual(c) == Decimal("279.00")
    mods = {x["clave"]: x for x in c["modulos"]}
    assert mods["afore"]["incluido"] and mods["agenda"]["incluido"] and mods["agenda"].get("nucleo")
    assert mods["connect"]["incluido"] and mods["connect"]["unitario"] is None
    assert len([x for x in c["lineas"] if x["tipo"] == "recurrente"]) == 1  # el núcleo no genera líneas con cobro


def test_independiente_afore_y_evidencia(db, cat):
    assert mensual(calc(db, cat["independiente"], ["afore", "evidencia"])) == Decimal("478.00")


def test_independiente_no_incluye_escrituracion(db, cat):
    c = calc(db, cat["independiente"], ["escrituracion"])
    assert mensual(c) == Decimal("769.00")  # 279 del plan + 490: escrituración no puede ser la especialidad incluida
    with pytest.raises(HTTPException):
        calc(db, cat["independiente"], ["escrituracion"], incluidos=["escrituracion"])


def test_independiente_pensiones_fijas(db, cat):
    c = calc(db, cat["independiente_pensiones"], ["afore", "nomina"])
    assert mensual(c) == Decimal("379.00")
    assert {x["clave"] for x in c["modulos"] if x.get("fijo")} == {"afore", "nomina"}
    with pytest.raises(HTTPException) as e:
        calc(db, cat["independiente_pensiones"], ["afore"])
    assert e.value.status_code == 422 and "no se pueden quitar" in e.value.detail


def test_despacho_tres_especialidades(db, cat):
    assert mensual(calc(db, cat["despacho"], ["nomina", "afore", "evidencia"])) == Decimal("1389.00")


@pytest.mark.parametrize("plan,base", [("independiente", "279"), ("despacho", "1090"), ("medio", "2390")])
def test_escrituracion_adicional_490(db, cat, plan, base):
    p = cat[plan]
    llenas = ["nomina", "afore", "evidencia", "contratos", "rh"][: p.modulos_incluidos]
    assert mensual(calc(db, p, llenas + ["escrituracion"])) == Decimal(base) + Decimal("490")


def test_premium_incluye_todo_y_conviene(db, cat):
    """Premium trae todas las especialidades (también Escrituración), 40 usuarios y 100 GB, y sale más barato que
    armar Despacho con extras; el costo por usuario baja conforme crece el plan."""
    p = cat["premium"]
    assert (p.modulos_incluidos, p.usuarios, p.almacenamiento_gb) == (6, 40, 100)
    todas = ["nomina", "afore", "evidencia", "contratos", "rh", "escrituracion"]
    c = calc(db, p, todas)
    assert mensual(c) == Decimal("5000.00") and all(x["incluido"] for x in c["modulos"])
    armado = mensual(calc(db, cat["despacho"], todas, usuarios_extra=35, bloques_extra=4))  # 15 GB + 4×25 GB ≥ 100 GB
    assert armado > Decimal("5000")
    por_usuario = [cat[k].precio_mensual / cat[k].usuarios for k in ("despacho", "medio", "premium")]
    assert por_usuario == sorted(por_usuario, reverse=True)


def test_usuario_adicional_99(db, cat):
    assert mensual(calc(db, cat["despacho"], ["nomina"], usuarios_extra=2)) == Decimal("1090") + 2 * Decimal("99")


def test_completo_y_laboral(db, cat):
    assert mensual(calc(db, cat["independiente_completo"], ["nomina", "afore", "evidencia", "contratos", "rh"])) == Decimal("549.00")
    assert mensual(calc(db, cat["independiente_laboral"], ["nomina", "evidencia", "afore"])) == Decimal("578.00")  # 379 + afore 199


def test_nucleo_siempre_contratado(db, org):
    from app.services import modulos
    e = modulos.estado(db, org.org_id)
    assert all(e[k]["contratado"] and e[k]["activo"] for k in modulos.NUCLEO)
    modulos.fijar(db, org.org_id, "agenda", contratado=False)
    assert modulos.estado(db, org.org_id)["agenda"]["contratado"] is True
    modulos.fijar(db, org.org_id, "agenda", activo=False)  # el despacho sí puede apagarlo
    assert modulos.estado(db, org.org_id)["agenda"]["activo"] is False


def test_precio_fundador():
    mx = timezone.utc
    assert cm.precio_fundador_hasta(datetime(2027, 3, 31, 23, 0, tzinfo=mx).replace(hour=5), date(2027, 4, 1)) == date(2028, 3, 31)
    assert cm.precio_fundador_hasta(datetime(2027, 4, 2, 12, tzinfo=mx), date(2027, 4, 2)) is None
    assert cm.precio_fundador_hasta(datetime(2026, 12, 10, tzinfo=mx), date(2026, 12, 10)) == date(2027, 12, 9)
