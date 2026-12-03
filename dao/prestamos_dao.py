from datetime import date

from db import consultar, consultar_uno, ejecutar_sp

_ultima_tarea_diaria = None


def tareas_diarias():
    """Expira solicitudes y marca préstamos vencidos una vez al día (al abrir el panel)."""
    global _ultima_tarea_diaria
    if _ultima_tarea_diaria == date.today():
        return
    ejecutar_sp("SP_ExpirarSolicitudes", {}, {"afectados": "INT"})
    ejecutar_sp("SP_ActualizarPrestamosVencidos", {}, {"afectados": "INT"})
    _ultima_tarea_diaria = date.today()


def panel():
    return consultar_uno("SELECT * FROM VW_Panel")


# ---------- Solicitudes ----------

def solicitudes_registradas():
    return consultar("SELECT * FROM VW_SolicitudPrestamo WHERE estado = 'Registrada' "
                     "ORDER BY fechaSolicitud")


def solicitud(id_solicitud):
    return consultar_uno("SELECT * FROM VW_SolicitudPrestamo WHERE idSolicitudPrestamo = ?",
                         (id_solicitud,))


def solicitudes_de_usuario(id_usuario):
    return consultar("SELECT TOP 20 * FROM VW_SolicitudPrestamo WHERE idUsuario = ? "
                     "ORDER BY fechaSolicitud DESC", (id_usuario,))


def solicitar(id_usuario, id_material):
    return ejecutar_sp("SP_SolicitarPrestamo", {"idUsuario": id_usuario, "idMaterial": id_material},
                       {"idSolicitud": "INT", "mensaje": "VARCHAR(300)"})


def cancelar_solicitud(id_solicitud, id_usuario):
    return ejecutar_sp("SP_CancelarSolicitudPrestamo",
                       {"idSolicitud": id_solicitud, "idUsuario": id_usuario})["mensaje"]


def rechazar_solicitud(id_solicitud, id_admin, motivo):
    return ejecutar_sp("SP_RechazarSolicitudPrestamo",
                       {"idSolicitud": id_solicitud, "idAdministrador": id_admin, "motivo": motivo})["mensaje"]


# ---------- Préstamos y devoluciones ----------

def registrar_prestamo(id_usuario, id_admin, numeros_adquisicion, id_solicitud=None):
    return ejecutar_sp("SP_RegistrarPrestamo", {
        "idUsuario": id_usuario,
        "idAdministrador": id_admin,
        "numerosAdquisicion": numeros_adquisicion,
        "idSolicitud": id_solicitud,
    }, {"idPrestamo": "INT", "mensaje": "VARCHAR(300)"})


def registrar_devolucion(numero_adquisicion, id_admin, danado):
    return ejecutar_sp("SP_RegistrarDevolucion", {
        "numeroAdquisicion": numero_adquisicion, "idAdministrador": id_admin, "danado": 1 if danado else 0,
    }, {"idMulta": "INT", "mensaje": "VARCHAR(300)"})


def declarar_perdida(numero_adquisicion, id_admin):
    return ejecutar_sp("SP_DeclararPerdida",
                       {"numeroAdquisicion": numero_adquisicion, "idAdministrador": id_admin},
                       {"idMulta": "INT", "mensaje": "VARCHAR(300)"})


def prestamos_activos(buscar=None):
    sql = "SELECT * FROM VW_PrestamoDetalle WHERE estadoDetalle = 'Prestado'"
    params = []
    if buscar:
        sql += " AND (numeroControl LIKE ? OR usuario LIKE ? OR titulo LIKE ? OR numeroAdquisicion LIKE ?)"
        params += [f"%{buscar}%"] * 4
    sql += " ORDER BY fechaLimite, usuario"
    return consultar(sql, params)


def prestamos_de_usuario(id_usuario):
    return consultar("SELECT TOP 30 * FROM VW_PrestamoDetalle WHERE idUsuario = ? "
                     "ORDER BY CASE WHEN estadoDetalle = 'Prestado' THEN 0 ELSE 1 END, fechaPrestamo DESC",
                     (id_usuario,))


def ocupacion_usuario(id_usuario):
    return consultar_uno("SELECT dbo.FN_MaterialesEnPoder(?) AS enPoder, "
                         "dbo.FN_SolicitudesRegistradas(?) AS solicitudes, "
                         "(SELECT maxMateriales FROM VW_Usuario WHERE idUsuario = ?) AS maximo",
                         (id_usuario, id_usuario, id_usuario))
