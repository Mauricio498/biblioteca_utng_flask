from db import consultar, consultar_uno, ejecutar_sp


def buscar_por_numero_control(numero_control):
    return consultar_uno("SELECT * FROM VW_Usuario WHERE numeroControl = ?", (numero_control,))


def buscar_por_id(id_usuario):
    return consultar_uno("SELECT * FROM VW_Usuario WHERE idUsuario = ?", (id_usuario,))


def registrar_intento_login(numero_control, password_valido):
    r = ejecutar_sp("SP_RegistrarIntentoLogin",
                    {"numeroControl": numero_control, "passwordValido": 1 if password_valido else 0},
                    {"resultado": "INT"})
    return r.get("resultado", 1)


def registrar_acceso_invitado():
    ejecutar_sp("SP_RegistrarAccesoInvitado", {}, {})


def cambiar_password(id_usuario, password_hash):
    return ejecutar_sp("SP_CambiarPassword",
                       {"idUsuario": id_usuario, "passwordHashNuevo": password_hash})["mensaje"]


def listar(id_operador, buscar=None):
    return consultar("SET NOCOUNT ON; EXEC SP_ListarUsuarios @idOperador = ?, @buscar = ?",
                     (id_operador, buscar or None))


def roles_asignables(nivel_operador):
    return consultar("SELECT idRol, nombre, nivel FROM Rol WHERE nivel < ? ORDER BY nivel DESC, nombre",
                     (nivel_operador,))


def areas():
    return consultar("SELECT idArea, nombre, siglas FROM Area ORDER BY nombre")


def alta(id_operador, datos, password_hash):
    return ejecutar_sp("SP_AltaUsuario", {
        "idOperador": id_operador,
        "numeroControl": datos["numeroControl"],
        "nombre": datos["nombre"],
        "correo": datos.get("correo") or None,
        "telefono": datos.get("telefono") or None,
        "passwordHashTemporal": password_hash,
        "idRol": datos["idRol"],
        "idArea": datos.get("idArea") or None,
    }, {"idUsuario": "INT", "mensaje": "VARCHAR(300)"})


def modificar(id_operador, id_usuario, datos):
    return ejecutar_sp("SP_ModificarUsuario", {
        "idOperador": id_operador,
        "idUsuario": id_usuario,
        "nombre": datos["nombre"],
        "correo": datos.get("correo") or None,
        "telefono": datos.get("telefono") or None,
        "idRol": datos["idRol"],
        "idArea": datos.get("idArea") or None,
    })["mensaje"]


def baja(id_operador, id_usuario, motivo):
    return ejecutar_sp("SP_BajaUsuario",
                       {"idOperador": id_operador, "idUsuario": id_usuario, "motivo": motivo})["mensaje"]


def reactivar(id_operador, id_usuario):
    return ejecutar_sp("SP_ReactivarUsuario",
                       {"idOperador": id_operador, "idUsuario": id_usuario})["mensaje"]


def restablecer_password(id_operador, id_usuario, password_hash):
    return ejecutar_sp("SP_RestablecerPassword", {
        "idOperador": id_operador, "idUsuario": id_usuario, "passwordHashTemporal": password_hash,
    })["mensaje"]


def motivo_bloqueo(id_usuario):
    fila = consultar_uno("SELECT dbo.FN_MotivoBloqueo(?) AS motivo", (id_usuario,))
    return fila["motivo"] if fila else None
