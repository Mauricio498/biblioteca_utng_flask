from dotenv import load_dotenv
load_dotenv()
from db import obtener_conexion

with obtener_conexion() as con:
    print(con.cursor().execute("SELECT DB_NAME()").fetchone()[0])