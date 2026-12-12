from contextlib import contextmanager

import pytest
from sqlalchemy import text
from sqlalchemy.sql import sqltypes

from ecobici import redshift


@pytest.fixture(autouse=True)
def entorno_limpio(monkeypatch):
    for name in ("HOST", "PORT", "DB", "USER", "PASSWORD", "SCHEMA"):
        monkeypatch.delenv(f"REDSHIFT_{name}", raising=False)


def _configurar(monkeypatch):
    monkeypatch.setenv("REDSHIFT_HOST", "cluster.example.com")
    monkeypatch.setenv("REDSHIFT_DB", "pda")
    monkeypatch.setenv("REDSHIFT_USER", "usuario")
    monkeypatch.setenv("REDSHIFT_PASSWORD", "secreto")
    monkeypatch.setenv("REDSHIFT_SCHEMA", "2026_esquema")


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=None):
        self.conn.executed.append((sql, params))

    def fetchone(self):
        return (self.conn.count,)


class FakeConnection:
    """Conexión de mentira: guarda las sentencias y simula el COUNT final."""

    def __init__(self, count):
        self.count = count
        self.executed = []
        self.transactions = 0

    @contextmanager
    def transaction(self):
        self.transactions += 1
        yield

    def cursor(self):
        return FakeCursor(self)


def test_sin_variables_no_hay_configuracion():
    assert redshift.load_redshift_settings() is None


def test_falta_una_variable_no_hay_configuracion(monkeypatch):
    _configurar(monkeypatch)
    monkeypatch.delenv("REDSHIFT_PASSWORD")
    assert redshift.load_redshift_settings() is None


def test_lee_la_configuracion_del_entorno(monkeypatch):
    _configurar(monkeypatch)
    settings = redshift.load_redshift_settings()
    assert settings is not None
    assert settings.host == "cluster.example.com"
    assert settings.port == 5439
    assert settings.schema == "2026_esquema"


def test_entrecomilla_el_esquema_que_empieza_con_numero():
    assert redshift.quote_identifier("2026_esquema") == '"2026_esquema"'
    assert redshift.quote_identifier('a"b') == '"a""b"'


@pytest.mark.parametrize(
    ("tipo", "esperado"),
    [
        (sqltypes.Text(), "VARCHAR(256)"),
        (sqltypes.Integer(), "INTEGER"),
        (sqltypes.BigInteger(), "BIGINT"),
        (sqltypes.Float(), "DOUBLE PRECISION"),
        (sqltypes.Boolean(), "BOOLEAN"),
        (sqltypes.Date(), "DATE"),
        (sqltypes.DateTime(), "TIMESTAMP"),
        (sqltypes.DateTime(timezone=True), "TIMESTAMPTZ"),
    ],
)
def test_traduce_los_tipos_a_redshift(tipo, esperado):
    assert redshift.redshift_type(tipo) == esperado


def test_un_tipo_desconocido_da_un_error_claro():
    with pytest.raises(ValueError, match="Tipo sin equivalente"):
        redshift.redshift_type(sqltypes.LargeBinary())


def test_arma_el_create_y_el_insert():
    columnas = [("id", "VARCHAR(256)"), ("n", "BIGINT")]
    assert redshift.create_table_sql("2026_x", "t", columnas) == (
        'CREATE TABLE "2026_x"."t" ("id" VARCHAR(256), "n" BIGINT)'
    )
    assert redshift.insert_sql("2026_x", "t", ["id", "n"], 2) == (
        'INSERT INTO "2026_x"."t" ("id", "n") VALUES (%s, %s), (%s, %s)'
    )


def test_parte_las_filas_en_tandas():
    filas = [(i,) for i in range(1100)]
    tamanios = [len(tanda) for tanda in redshift.chunks(filas, 500)]
    assert tamanios == [500, 500, 100]


def test_lee_columnas_y_filas_de_la_base(engine):
    with engine.begin() as conn:
        conn.execute(
            text("CREATE TABLE raw.ejemplo (id TEXT, n INTEGER, llueve BOOLEAN)")
        )
        conn.execute(text("INSERT INTO raw.ejemplo VALUES ('a', 1, 1), ('b', 2, 0)"))
    columnas, filas = redshift.read_table(engine, "ejemplo", schema="raw")
    assert columnas == [
        ("id", "VARCHAR(256)"),
        ("n", "INTEGER"),
        ("llueve", "BOOLEAN"),
    ]
    assert filas == [("a", 1, 1), ("b", 2, 0)]


def test_leer_una_tabla_que_no_existe_da_un_error_claro(engine):
    with pytest.raises(RuntimeError, match="¿Corrió dbt"):
        redshift.read_table(engine, "no_existe", schema="raw")


def test_reemplazar_borra_crea_e_inserta_en_una_transaccion():
    conn = FakeConnection(count=3)
    columnas = [("id", "VARCHAR(256)")]
    filas = [("a",), ("b",), ("c",)]
    assert redshift.replace_table(conn, "2026_x", "t", columnas, filas) == 3
    sentencias = [sql.split(" (")[0] for sql, _ in conn.executed]
    assert sentencias[0] == 'DROP TABLE IF EXISTS "2026_x"."t"'
    assert sentencias[1] == 'CREATE TABLE "2026_x"."t"'
    assert conn.executed[2][1] == ["a", "b", "c"]
    assert conn.transactions == 1


def test_si_el_conteo_no_coincide_falla():
    conn = FakeConnection(count=2)
    with pytest.raises(RuntimeError, match="se enviaron 3 filas"):
        redshift.replace_table(
            conn, "2026_x", "t", [("id", "VARCHAR(256)")], [("a",), ("b",), ("c",)]
        )
