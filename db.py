"""Conexión a SQL Server y funciones de apoyo para consultas y procedimientos."""
import os
from contextlib import closing, contextmanager

import pyodbc


def _escapar(valor):
    """Envuelve valores en llaves para que caracteres como ';' o '}' no rompan la cadena ODBC."""
    return "{" + str(valor).replace("}", "}}") + "}"


def obtener_conexion():
    driver = os.environ.get("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    confiar = os.environ.get("DB_TRUST_CERT", "yes")
    servidor = os.environ.get("DB_SERVER", "localhost")
    base_datos = os.environ.get("DB_NAME", "BibliotecaUTNG")

    cadena = (
        f"DRIVER={{{driver}}};"
        f"SERVER={_escapar(servidor)};"
        f"DATABASE={_escapar(base_datos)};"
        f"Encrypt=yes;TrustServerCertificate={confiar};"
    )

    if os.environ.get("DB_USER"):
        usuario = _escapar(os.environ["DB_USER"])
        contrasena = _escapar(os.environ["DB_PASSWORD"])
        cadena += f"UID={usuario};PWD={contrasena};"
    else:
        cadena += "Trusted_Connection=yes;"

    # autocommit=True: cada procedimiento maneja su propia transacción
    return pyodbc.connect(cadena, autocommit=True, timeout=10)


def _filas_a_dict(cursor):
    # Algunos procedimientos devuelven primero conteos sin columnas; se saltan
    while cursor.description is None:
        if not cursor.nextset():
            return []
    columnas = [c[0] for c in cursor.description]
    return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]


def consultar(sql, params=()):
    """Ejecuta un SELECT (o un EXEC que devuelve filas) y regresa una lista de dict."""
    with closing(obtener_conexion()) as con:
        cur = con.cursor()
        cur.execute(sql, params)
        return _filas_a_dict(cur)


def consultar_uno(sql, params=()):
    filas = consultar(sql, params)
    return filas[0] if filas else None


def ejecutar(sql, params=()):
    """INSERT / UPDATE / DELETE simples."""
    with closing(obtener_conexion()) as con:
        con.cursor().execute(sql, params)


def ejecutar_sp(nombre, entradas, salidas=None):
    """Llama un procedimiento con parámetros OUTPUT y regresa sus valores en un dict.

    entradas: {"idUsuario": 5, "motivo": "..."}  (nombres sin @)
    salidas:  {"idPrestamo": "INT", "mensaje": "VARCHAR(300)"}
    """
    salidas = salidas if salidas is not None else {"mensaje": "VARCHAR(300)"}

    argumentos = [f"@{k} = ?" for k in entradas]
    argumentos += [f"@{k} = @{k} OUTPUT" for k in salidas]

    sql = "SET NOCOUNT ON;\n"
    if salidas:
        sql += "DECLARE " + ", ".join(f"@{k} {t}" for k, t in salidas.items()) + ";\n"
    sql += f"EXEC {nombre} " + ", ".join(argumentos) + ";\n"
    if salidas:
        sql += "SELECT " + ", ".join(f"@{k} AS {k}" for k in salidas) + ";"

    with closing(obtener_conexion()) as con:
        cur = con.cursor()
        cur.execute(sql, list(entradas.values()))
        if not salidas:
            return {}
        filas = _filas_a_dict(cur)
        return filas[0] if filas else {}


@contextmanager
def transaccion():
    """Varias instrucciones que se guardan juntas o no se guarda ninguna."""
    con = obtener_conexion()
    con.autocommit = False
    try:
        yield con.cursor()
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
