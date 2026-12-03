"""Alta y edición del acervo: materiales, autores, editoriales, categorías y ejemplares."""
from db import consultar, consultar_uno, ejecutar, ejecutar_sp, transaccion

# Catálogos simples que se pueden consultar, agregar y renombrar
CATALOGOS = {
    "autores":     {"tabla": "Autor",     "id": "idAutor",     "uso": "MaterialAutor", "titulo": "Autores"},
    "editoriales": {"tabla": "Editorial", "id": "idEditorial", "uso": "Material",      "titulo": "Editoriales"},
    "categorias":  {"tabla": "Categoria", "id": "idCategoria", "uso": "Material",      "titulo": "Categorías"},
}


# ---------- Consultas ----------

def tipos():
    return consultar("SELECT idTipoMaterial, nombre, esPrestable FROM TipoMaterial ORDER BY nombre")


def nombres(clave):
    c = CATALOGOS[clave]
    return [f["nombre"] for f in consultar(f"SELECT nombre FROM {c['tabla']} ORDER BY nombre")]


def listar_catalogo(clave):
    c = CATALOGOS[clave]
    return consultar(
        f"SELECT T.{c['id']} AS id, T.nombre, "
        f"(SELECT COUNT(*) FROM {c['uso']} U WHERE U.{c['id']} = T.{c['id']}) AS usos "
        f"FROM {c['tabla']} T ORDER BY T.nombre")


def material(id_material):
    return consultar_uno("SELECT * FROM VW_CatalogoMaterial WHERE idMaterial = ?", (id_material,))


def ejemplares(id_material):
    return consultar("SELECT * FROM Ejemplar WHERE idMaterial = ? ORDER BY numeroAdquisicion", (id_material,))


def adquisiciones(id_material):
    return consultar("SELECT A.*, U.nombre AS registro FROM Adquisicion A "
                     "INNER JOIN Usuario U ON U.idUsuario = A.idSuperadministrador "
                     "WHERE A.idMaterial = ? ORDER BY A.fechaAdquisicion DESC", (id_material,))


def solicitudes_aceptadas():
    return consultar("SELECT idSolicitudAdquisicion, titulo, autor, editorial FROM SolicitudAdquisicion "
                     "WHERE estado = 'Aceptada' ORDER BY fechaSolicitud")


def solicitud_adquisicion(id_solicitud):
    return consultar_uno("SELECT * FROM SolicitudAdquisicion WHERE idSolicitudAdquisicion = ?", (id_solicitud,))


# ---------- Alta y edición de material ----------

def _id_por_nombre(cur, clave, nombre):
    """Busca el autor/editorial/categoría por nombre y, si no existe, lo da de alta."""
    c = CATALOGOS[clave]
    cur.execute(f"SELECT {c['id']} FROM {c['tabla']} WHERE nombre = ?", nombre)
    fila = cur.fetchone()
    if fila:
        return fila[0]
    cur.execute(f"INSERT INTO {c['tabla']} (nombre) OUTPUT INSERTED.{c['id']} VALUES (?)", nombre)
    return cur.fetchone()[0]


def guardar_material(id_operador, datos, id_material=None):
    """Inserta o actualiza el material con sus autores. Regresa el idMaterial."""
    with transaccion() as cur:
        id_categoria = _id_por_nombre(cur, "categorias", datos["categoria"])
        id_editorial = _id_por_nombre(cur, "editoriales", datos["editorial"]) if datos["editorial"] else None
        valores = (datos["titulo"], datos["isbn"], datos["anio"], datos["edicion"], datos["clasificacion"],
                   datos["descripcion"], datos["idTipoMaterial"], id_categoria, id_editorial)

        if id_material is None:
            cur.execute("INSERT INTO Material (titulo, isbn, anioPublicacion, edicion, clasificacion, descripcion, "
                        "idTipoMaterial, idCategoria, idEditorial) OUTPUT INSERTED.idMaterial "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", valores)
            id_material = cur.fetchone()[0]
            operacion = "Alta"
        else:
            cur.execute("UPDATE Material SET titulo = ?, isbn = ?, anioPublicacion = ?, edicion = ?, "
                        "clasificacion = ?, descripcion = ?, idTipoMaterial = ?, idCategoria = ?, idEditorial = ? "
                        "WHERE idMaterial = ?", valores + (id_material,))
            cur.execute("DELETE FROM MaterialAutor WHERE idMaterial = ?", id_material)
            operacion = "Modificacion"

        for nombre in datos["autores"]:
            cur.execute("INSERT INTO MaterialAutor (idMaterial, idAutor) VALUES (?, ?)",
                        id_material, _id_por_nombre(cur, "autores", nombre))

        cur.execute("EXEC SP_RegistrarBitacora ?, ?, 'Material', ?, ?",
                    id_operador, operacion, str(id_material), datos["titulo"][:500])
    return id_material


def isbn_ocupado(isbn, id_material=None):
    if not isbn:
        return False
    fila = consultar_uno("SELECT idMaterial FROM Material WHERE isbn = ?", (isbn,))
    return fila is not None and fila["idMaterial"] != id_material


# ---------- Ejemplares ----------

def registrar_adquisicion(id_super, id_material, datos):
    return ejecutar_sp("SP_RegistrarAdquisicion", {
        "idSuperadministrador": id_super,
        "idMaterial": id_material,
        "tipo": datos["tipo"],
        "proveedor": datos["proveedor"] or None,
        "costoTotal": datos["costo"],
        "numerosAdquisicion": datos["etiquetas"],
        "ubicacion": datos["ubicacion"] or None,
        "idSolicitud": datos["idSolicitud"],
    }, {"idAdquisicion": "INT", "mensaje": "VARCHAR(300)"})


def cambiar_estado_ejemplar(id_ejemplar, nuevo_estado, id_operador):
    return ejecutar_sp("SP_CambiarEstadoEjemplar", {
        "idEjemplar": id_ejemplar, "nuevoEstado": nuevo_estado, "idOperador": id_operador,
    })["mensaje"]


def siguiente_etiqueta(id_material, ejemplares_actuales):
    """Sugiere la siguiente etiqueta con el formato del script: ADQ-<material>-<n>."""
    prefijo = f"ADQ-{id_material:03d}-"
    usados = [int(e["numeroAdquisicion"][len(prefijo):]) for e in ejemplares_actuales
              if e["numeroAdquisicion"].startswith(prefijo) and e["numeroAdquisicion"][len(prefijo):].isdigit()]
    return f"{prefijo}{max(usados, default=0) + 1}"


# ---------- Catálogos simples ----------

def agregar_a_catalogo(clave, nombre, id_operador):
    c = CATALOGOS[clave]
    if consultar_uno(f"SELECT 1 AS x FROM {c['tabla']} WHERE nombre = ?", (nombre,)):
        return False
    ejecutar(f"INSERT INTO {c['tabla']} (nombre) VALUES (?)", (nombre,))
    ejecutar("EXEC SP_RegistrarBitacora ?, 'Alta', ?, NULL, ?", (id_operador, c["tabla"], nombre))
    return True


def renombrar_en_catalogo(clave, id_registro, nombre, id_operador):
    c = CATALOGOS[clave]
    otro = consultar_uno(f"SELECT {c['id']} AS id FROM {c['tabla']} WHERE nombre = ?", (nombre,))
    if otro and otro["id"] != id_registro:
        return False
    ejecutar(f"UPDATE {c['tabla']} SET nombre = ? WHERE {c['id']} = ?", (nombre, id_registro))
    ejecutar("EXEC SP_RegistrarBitacora ?, 'Modificacion', ?, ?, ?",
             (id_operador, c["tabla"], str(id_registro), nombre))
    return True
