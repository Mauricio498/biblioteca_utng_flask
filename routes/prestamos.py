from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao import catalogo_dao, prestamos_dao, usuarios_dao
from routes.seguridad import ADMIN, SUPERADMIN, id_usuario, requiere_nivel

prestamos_bp = Blueprint("prestamos", __name__, url_prefix="/prestamos")
PERSONAL = (ADMIN, SUPERADMIN)


@prestamos_bp.route("/")
@requiere_nivel(*PERSONAL)
def prestamos():
    prestamos_dao.tareas_diarias()
    buscar = request.args.get("buscar", "").strip()

    # "Atender" una solicitud: se precarga el formulario de préstamo
    atendiendo, sugeridos = None, []
    id_sol = request.args.get("solicitud", type=int)
    if id_sol:
        atendiendo = prestamos_dao.solicitud(id_sol)
        if atendiendo and atendiendo["estado"] == "Registrada":
            sugeridos = catalogo_dao.ejemplares_disponibles([atendiendo["idMaterial"]]).get(
                atendiendo["idMaterial"], [])
        else:
            atendiendo = None

    return render_template("pages/loans.html", active_page="loans", page_title="Préstamos y devoluciones",
                           solicitudes=prestamos_dao.solicitudes_registradas(),
                           activos=prestamos_dao.prestamos_activos(buscar), buscar=buscar,
                           atendiendo=atendiendo, sugeridos=sugeridos)


@prestamos_bp.route("/registrar", methods=["POST"])
@requiere_nivel(*PERSONAL)
def registrar():
    numero = request.form.get("numeroControl", "").strip()
    ejemplares = request.form.get("ejemplares", "").strip()
    id_solicitud = request.form.get("idSolicitud", type=int)

    usuario = usuarios_dao.buscar_por_numero_control(numero)
    if usuario is None:
        flash(f"No existe una cuenta con el número de control {numero}. Dala de alta en Usuarios.", "error")
        return redirect(url_for("prestamos.prestamos"))

    r = prestamos_dao.registrar_prestamo(usuario["idUsuario"], id_usuario(), ejemplares, id_solicitud)
    flash(r["mensaje"], "success" if r.get("idPrestamo") else "error")
    if not r.get("idPrestamo") and id_solicitud:
        return redirect(url_for("prestamos.prestamos", solicitud=id_solicitud))
    return redirect(url_for("prestamos.prestamos"))


@prestamos_bp.route("/devolver", methods=["POST"])
@requiere_nivel(*PERSONAL)
def devolver():
    numero = request.form.get("numeroAdquisicion", "").strip()
    r = prestamos_dao.registrar_devolucion(numero, id_usuario(), request.form.get("danado") == "1")
    ok = r["mensaje"].startswith("Devolución registrada")
    flash(r["mensaje"], "success" if ok else "error")
    return redirect(url_for("prestamos.prestamos"))


@prestamos_bp.route("/perdida", methods=["POST"])
@requiere_nivel(*PERSONAL)
def perdida():
    numero = request.form.get("numeroAdquisicion", "").strip()
    r = prestamos_dao.declarar_perdida(numero, id_usuario())
    flash(r["mensaje"], "success" if r.get("idMulta") else "error")
    return redirect(url_for("prestamos.prestamos"))


@prestamos_bp.route("/solicitudes/<int:id_solicitud>/rechazar", methods=["POST"])
@requiere_nivel(*PERSONAL)
def rechazar(id_solicitud):
    mensaje = prestamos_dao.rechazar_solicitud(id_solicitud, id_usuario(),
                                               request.form.get("motivo", "").strip())
    flash(mensaje, "success" if mensaje == "Solicitud rechazada." else "error")
    return redirect(url_for("prestamos.prestamos"))
