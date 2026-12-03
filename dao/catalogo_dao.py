from db import consultar, ejecutar_sp


def tipos_material():
    return consultar("SELECT idTipoMaterial, nombre FROM TipoMaterial ORDER BY nombre")


def buscar(termino=None, tipo=None):
    sql = "SELECT * FROM VW_CatalogoMaterial WHERE estado = 'Activo'"
    params = []
    if termino:
        sql += (" AND (titulo LIKE ? OR isbn LIKE ? OR autores LIKE ?"
                " OR clasificacion LIKE ? OR categoria LIKE ?)")
        params += [f"%{termino}%"] * 5
    if tipo:
        sql += " AND tipoMaterial = ?"
        params.append(tipo)
    sql += " ORDER BY titulo"
    return consultar(sql, params)


def ejemplares_disponibles(ids_material):
    """{idMaterial: ['ADQ-001-1', ...]} para que el personal sepa qué etiqueta entregar."""
    if not ids_material:
        return {}
    marcas = ",".join("?" * len(ids_material))
    filas = consultar(
        f"SELECT idMaterial, numeroAdquisicion FROM Ejemplar "
        f"WHERE estado = 'Disponible' AND idMaterial IN ({marcas}) ORDER BY numeroAdquisicion",
        list(ids_material))
    resultado = {}
    for f in filas:
        resultado.setdefault(f["idMaterial"], []).append(f["numeroAdquisicion"])
    return resultado


def registrar_busqueda(id_usuario, termino, resultados):
    ejecutar_sp("SP_RegistrarBusqueda",
                {"idUsuario": id_usuario, "termino": termino, "resultados": resultados}, {})


def baja_material(id_material, id_operador):
    return ejecutar_sp("SP_BajaMaterial",
                       {"idMaterial": id_material, "idOperador": id_operador})["mensaje"]
