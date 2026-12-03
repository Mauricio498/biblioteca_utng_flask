from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from dao import usuarios_dao
from routes.seguridad import (ADMIN, SUPERADMIN, iniciar_sesion, iniciar_sesion_invitado,
                              usuario_actual)

auth_bp = Blueprint("auth", __name__)

MENSAJES_LOGIN = {
    1: "Número de control o contraseña incorrectos.",
    2: "La cuenta está dada de baja. Acude a la biblioteca.",
    3: "Cuenta bloqueada temporalmente por intentos fallidos. Intenta en unos minutos.",
}


@auth_bp.route("/")
def login():
    if usuario_actual() and not session.get("debe_cambiar_password"):
        return redirect(url_for("auth.inicio_por_rol"))
    return render_template("auth/login.html")


@auth_bp.route("/entrar", methods=["POST"])
def entrar():
    numero = request.form.get("numeroControl", "").strip()
    password = request.form.get("password", "")
    if not numero or not password:
        flash("Escribe tu número de control y tu contraseña.", "error")
        return redirect(url_for("auth.login"))

    fila = usuarios_dao.buscar_por_numero_control(numero)
    valido = bool(fila) and check_password_hash(fila["passwordHash"], password)
    resultado = usuarios_dao.registrar_intento_login(numero, valido)

    if resultado != 0:
        flash(MENSAJES_LOGIN.get(resultado, "No se pudo iniciar sesión."), "error")
        return redirect(url_for("auth.login"))

    iniciar_sesion(fila)
    if fila["cambiarPassword"]:
        session["debe_cambiar_password"] = True
        flash("Es tu primer ingreso o tu contraseña fue restablecida: define una nueva.", "success")
        return redirect(url_for("auth.cambiar_password"))
    return redirect(url_for("auth.inicio_por_rol"))


@auth_bp.route("/invitado")
def invitado():
    usuarios_dao.registrar_acceso_invitado()
    iniciar_sesion_invitado()
    return redirect(url_for("catalogo.catalogo"))


@auth_bp.route("/inicio")
def inicio_por_rol():
    u = usuario_actual()
    if u is None:
        return redirect(url_for("auth.login"))
    if u["nivel"] in (ADMIN, SUPERADMIN):
        return redirect(url_for("panel.tablero"))
    if u["nivel"] == 1:
        return redirect(url_for("mi_cuenta.mis_prestamos"))
    return redirect(url_for("catalogo.catalogo"))


@auth_bp.route("/cambiar-password", methods=["GET", "POST"])
def cambiar_password():
    u = usuario_actual()
    if u is None or u["idUsuario"] is None:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        nueva = request.form.get("nueva", "")
        confirmar = request.form.get("confirmar", "")
        if len(nueva) < 8:
            flash("La contraseña debe tener al menos 8 caracteres.", "error")
        elif nueva != confirmar:
            flash("Las contraseñas no coinciden.", "error")
        else:
            mensaje = usuarios_dao.cambiar_password(
                u["idUsuario"], generate_password_hash(nueva, method="pbkdf2:sha256"))
            session.pop("debe_cambiar_password", None)
            flash(mensaje, "success")
            return redirect(url_for("auth.inicio_por_rol"))

    return render_template("auth/cambiar_password.html",
                           obligatorio=session.get("debe_cambiar_password", False))


@auth_bp.route("/salir")
def salir():
    session.clear()
    flash("Sesión cerrada.", "success")
    return redirect(url_for("auth.login"))
