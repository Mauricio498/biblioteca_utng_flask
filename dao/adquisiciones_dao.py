from db import consultar, ejecutar_sp


def listar_todas(estado=None):
    sql = ("SELECT SA.*, U.numeroControl, U.nombre AS usuario, U.rol "
           "FROM SolicitudAdquisicion SA INNER JOIN VW_Usuario U ON U.idUsuario = SA.idUsuario")
    params = []
    if estado:
        sql += " WHERE SA.estado = ?"
        params.append(estado)
    sql += " ORDER BY CASE WHEN SA.estado = 'Pendiente' THEN 0 ELSE 1 END, SA.fechaSolicitud DESC"
    return consultar(sql, params)


def de_usuario(id_usuario):
    return consultar("SELECT * FROM SolicitudAdquisicion WHERE idUsuario = ? ORDER BY fechaSolicitud DESC",
                     (id_usuario,))


def solicitar(id_usuario, datos):
    return ejecutar_sp("SP_SolicitarAdquisicion", {
        "idUsuario": id_usuario,
        "titulo": datos.get("titulo", ""),
        "autor": datos.get("autor") or None,
        "editorial": datos.get("editorial") or None,
        "justificacion": datos.get("justificacion", ""),
    }, {"idSolicitud": "INT", "mensaje": "VARCHAR(300)"})["mensaje"]


def responder(id_solicitud, id_super, aceptar, respuesta):
    return ejecutar_sp("SP_ResponderSolicitudAdquisicion", {
        "idSolicitud": id_solicitud, "idSuperadministrador": id_super,
        "aceptar": 1 if aceptar else 0, "respuesta": respuesta or None,
    })["mensaje"]
