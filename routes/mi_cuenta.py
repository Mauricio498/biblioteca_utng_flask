from flask import Blueprint, flash, redirect, render_template, url_for

from dao import multas_dao, prestamos_dao, usuarios_dao
from routes.seguridad import USUARIO, id_usuario, requiere_nivel

mi_cuenta_bp = Blueprint("mi_cuenta", __name__, url_prefix="/mi-cuenta")


@mi_cuenta_bp.route("/prestamos")
@requiere_nivel(USUARIO)
def mis_prestamos():
    uid = id_usuario()
    return render_template("pages/my_loans.html", active_page="my_loans", page_title="Mis préstamos",
                           bloqueo=usuarios_dao.motivo_bloqueo(uid),
                           ocupacion=prestamos_dao.ocupacion_usuario(uid),
                           solicitudes=prestamos_dao.solicitudes_de_usuario(uid),
                           prestamos=prestamos_dao.prestamos_de_usuario(uid),
                           multas=multas_dao.de_usuario(uid))


@mi_cuenta_bp.route("/solicitudes/<int:id_solicitud>/cancelar", methods=["POST"])
@requiere_nivel(USUARIO)
def cancelar(id_solicitud):
    mensaje = prestamos_dao.cancelar_solicitud(id_solicitud, id_usuario())
    flash(mensaje, "success" if mensaje == "Solicitud cancelada." else "error")
    return redirect(url_for("mi_cuenta.mis_prestamos"))
