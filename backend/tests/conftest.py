import os
import tempfile

URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://qc:qc@localhost:5432/quincena_test")
os.environ["DATABASE_URL"] = URL
os.environ["STORAGE_DIR"] = tempfile.mkdtemp(prefix="qc_test_")
os.environ["JWT_SECRETO"] = "secreto-solo-para-pruebas-0123456789abcdef"
os.environ["IA_HABILITADA"] = "false"

from sqlalchemy import create_engine, text as _text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

assert "test" in URL, "Las pruebas deben usar una base de datos de pruebas (su contenido se borra)."
try:  # crea la base de pruebas si no existe (p. ej. dentro de Docker Compose)
    _u = make_url(URL)
    with create_engine(_u.set(database="postgres"), isolation_level="AUTOCOMMIT").connect() as _c:
        if not _c.execute(_text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": _u.database}).scalar():
            _c.execute(_text(f'CREATE DATABASE "{_u.database}"'))
except Exception:
    pass

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app import models as m  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.routers import auth  # noqa: E402
from app.services.semilla import crear_catalogo_referencia  # noqa: E402
from app.security import hash_contrasena  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _esquema():
    assert "test" in URL, "Las pruebas deben usar una base de datos de pruebas."
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _limpiar():
    with engine.begin() as c:
        c.execute(text("TRUNCATE " + ", ".join(t.name for t in Base.metadata.sorted_tables) + " RESTART IDENTITY CASCADE"))
    auth._intentos.clear()
    from app.routers import evidencia_publica
    evidencia_publica._fallos_ip._eventos.clear()
    from app.routers import afore_publico
    afore_publico._fallos_ip._eventos.clear()
    from app.routers import leads_publico
    leads_publico._fallos_ip._eventos.clear()
    leads_publico._altas_ip._eventos.clear()
    from app.routers import legal
    legal._arco_ip._eventos.clear()
    from app.routers import plataforma as _plataforma
    _plataforma._intentos.clear()
    from app.routers import solicitudes
    solicitudes._envios.clear()
    from app.routers import acceso
    acceso._por_ip._eventos.clear()
    acceso._intentos.clear()
    from app.routers import mcp
    mcp._llamadas_ip._eventos.clear()
    from app.routers import tienda_publico
    tienda_publico._cotizar_ip._eventos.clear()
    tienda_publico._calculos_ip._eventos.clear()
    from app.routers import crecimiento_publico
    crecimiento_publico._casos_ip._eventos.clear()
    crecimiento_publico._consultas_ip._eventos.clear()
    from app.routers import chat_ventas
    chat_ventas._por_ip._eventos.clear()
    chat_ventas._global._eventos.clear()
    from app.routers import pension_publico
    for v in (pension_publico._codigos_ip, pension_publico._fallos_ip, pension_publico._subidas_ip):
        v._eventos.clear()
    from app.routers import liquidaciones_publico
    liquidaciones_publico._reportes_ip._eventos.clear()
    liquidaciones_publico._pension_ip._eventos.clear()
    from app.routers import comercial_publico
    comercial_publico._ver_ip._eventos.clear()
    comercial_publico._accion_ip._eventos.clear()
    yield


@pytest.fixture
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    with SessionLocal() as s:
        yield s


class Org:
    def __init__(self, cliente, n):
        # Alta directa (como la que hace Nomira desde su panel); el registro en línea se prueba en test_registro.py
        with SessionLocal() as s_:
            o = m.Organizacion(nombre=f"Org {n}")
            s_.add(o)
            s_.flush()
            s_.add(m.Usuario(organizacion_id=o.id, email=f"admin{n}@org{n}.test", nombre=f"Admin {n}",
                             hash_contrasena=hash_contrasena("Contrasena-Segura-1"), rol="administrador"))
            s_.commit()
        r = cliente.post("/api/auth/login", json={"email": f"admin{n}@org{n}.test", "contrasena": "Contrasena-Segura-1"})
        assert r.status_code == 200, r.text
        self.c = cliente
        self.h = {"Authorization": f"Bearer {r.json()['token']}"}
        self.org_id = r.json()["usuario"]["organizacion_id"]
        self.usuario_id = r.json()["usuario"]["id"]
        with SessionLocal() as s:
            v = crear_catalogo_referencia(s, self.org_id, self.usuario_id)
            s.commit()
            self.version_id, self.catalogo_id = v.id, v.catalogo_id

    def expediente(self, ini="2025-01-01", fin="2025-03-31", nombre="EJEMPLO SINTETICO MARIA FERNANDA", **kw):
        r = self.c.post("/api/expedientes", headers=self.h, json={
            "trabajador_nombre": nombre, "periodo_inicio": ini, "periodo_fin": fin,
            "catalogo_version_id": self.version_id, **kw})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def subir(self, eid, datos: bytes, nombre="recibos.pdf"):
        r = self.c.post(f"/api/expedientes/{eid}/documentos", headers=self.h,
                        files=[("archivos", (nombre, datos, "application/pdf"))])
        assert r.status_code == 201, r.text
        return r.json()

    def resultado(self, eid):
        r = self.c.get(f"/api/expedientes/{eid}/resultado", headers=self.h)
        assert r.status_code == 200, r.text
        return r.json()

    def usuario(self, rol, email):
        r = self.c.post("/api/usuarios", headers=self.h, json={
            "nombre": rol.title(), "email": email, "contrasena": "Contrasena-Segura-1", "rol": rol})
        assert r.status_code == 201, r.text
        t = self.c.post("/api/auth/login", json={"email": email, "contrasena": "Contrasena-Segura-1"}).json()["token"]
        return {"Authorization": f"Bearer {t}"}


@pytest.fixture
def org(cliente):
    return Org(cliente, 1)


@pytest.fixture
def org2(cliente):
    return Org(cliente, 2)


class Plataforma:
    """Quien opera Nomira: cuenta aparte, sin organización."""
    EMAIL, CONTRASENA = "dueno@nomira.test", "Plataforma-Segura-123"

    def __init__(self, cliente):
        from app.security import hash_contrasena
        self.c = cliente
        with SessionLocal() as s:
            s.add(m.AdminPlataforma(email=self.EMAIL, nombre="Dueño de Nomira", hash_contrasena=hash_contrasena(self.CONTRASENA),
                                    rol="superadministrador"))
            s.commit()
        r = cliente.post("/api/plataforma/login", json={"email": self.EMAIL, "contrasena": self.CONTRASENA})
        assert r.status_code == 200, r.text
        self.token = r.json()["token"]
        self.h = {"Authorization": f"Bearer {self.token}"}


@pytest.fixture
def plataforma(cliente):
    return Plataforma(cliente)
