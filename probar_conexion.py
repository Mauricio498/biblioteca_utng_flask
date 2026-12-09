from contextlib import closing
from dotenv import load_dotenv

load_dotenv(override=True)

from db import obtener_conexion

with closing(obtener_conexion()) as cn:
    cur = cn.cursor()
    cur.execute("SELECT DB_NAME() AS bd, SYSTEM_USER AS usuario")
    fila = cur.fetchone()
    print(f"¡Conexión exitosa! BD: {fila.bd} | Usuario: {fila.usuario}")
