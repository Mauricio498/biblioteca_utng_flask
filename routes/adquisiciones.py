from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao import adquisiciones_dao
from routes.seguridad import SUPERADMIN, USUARIO, id_usuario, nivel, requiere_nivel

adquisiciones_bp = Blueprint("adquisiciones", __name__, url_prefix="/adquisiciones")


@adquisiciones_bp.route("/")
@requiere_nivel(USUARIO, SUPERADMIN)
def adquisiciones():
    if nivel() == SUPERADMIN:
        estado = request.args.get("estado", "")
        solicitudes = adquisiciones_dao.listar_todas(estado or None)
    else:
        estado = ""
        solicitudes = adquisiciones_dao.de_usuario(id_usuario())
    return render_template("pages/requests.html", active_page="requests",
                           page_title="Solicitudes de adquisición", solicitudes=solicitudes, estado=estado)


@adquisiciones_bp.route("/solicitar", methods=["POST"])
@requiere_nivel(USUARIO)
def solicitar():
    mensaje = adquisiciones_dao.solicitar(id_usuario(), request.form)
    flash(mensaje, "success" if mensaje.startswith("Recomendación enviada") else "error")
    return redirect(url_for("adquisiciones.adquisiciones"))


@adquisiciones_bp.route("/<int:id_solicitud>/responder", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def responder(id_solicitud):
    aceptar = request.form.get("decision") == "aceptar"
    mensaje = adquisiciones_dao.responder(id_solicitud, id_usuario(), aceptar,
                                          request.form.get("respuesta", "").strip())
    flash(mensaje, "success" if mensaje.startswith("Solicitud ") else "error")
    return redirect(url_for("adquisiciones.adquisiciones"))
