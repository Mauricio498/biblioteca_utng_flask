from db import consultar, ejecutar_sp


def listar(solo_pendientes=True, buscar=None):
    sql = "SELECT * FROM VW_Multa WHERE 1 = 1"
    params = []
    if solo_pendientes:
        sql += " AND estado IN ('Pendiente', 'PagoParcial')"
    if buscar:
        sql += " AND (numeroControl LIKE ? OR usuario LIKE ? OR titulo LIKE ?)"
        params += [f"%{buscar}%"] * 3
    sql += " ORDER BY fechaGeneracion DESC"
    return consultar(sql, params)


def de_usuario(id_usuario):
    return consultar("SELECT * FROM VW_Multa WHERE idUsuario = ? ORDER BY fechaGeneracion DESC",
                     (id_usuario,))


def registrar_pago(id_multa, id_admin, monto):
    return ejecutar_sp("SP_RegistrarPago",
                       {"idMulta": id_multa, "idAdministrador": id_admin, "monto": monto})["mensaje"]


def condonar(id_multa, id_super, monto, motivo):
    return ejecutar_sp("SP_CondonarMulta", {
        "idMulta": id_multa, "idSuperadministrador": id_super, "monto": monto, "motivo": motivo,
    })["mensaje"]
