from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao import multas_dao
from routes.seguridad import ADMIN, SUPERADMIN, id_usuario, requiere_nivel

multas_bp = Blueprint("multas", __name__, url_prefix="/multas")


def _monto():
    try:
        return Decimal(request.form.get("monto", "").strip()).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


@multas_bp.route("/")
@requiere_nivel(ADMIN, SUPERADMIN)
def multas():
    todas = request.args.get("todas") == "1"
    buscar = request.args.get("buscar", "").strip()
    return render_template("pages/fines.html", active_page="fines", page_title="Multas y pagos",
                           multas=multas_dao.listar(not todas, buscar), todas=todas, buscar=buscar)


@multas_bp.route("/<int:id_multa>/pagar", methods=["POST"])
@requiere_nivel(ADMIN, SUPERADMIN)
def pagar(id_multa):
    monto = _monto()
    if monto is None:
        flash("Escribe un importe válido.", "error")
    else:
        mensaje = multas_dao.registrar_pago(id_multa, id_usuario(), monto)
        flash(mensaje, "error" if mensaje.startswith(("El importe", "La multa", "No tienes")) else "success")
    return redirect(request.referrer or url_for("multas.multas"))


@multas_bp.route("/<int:id_multa>/condonar", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def condonar(id_multa):
    monto = _monto()
    if monto is None:
        flash("Escribe un monto válido.", "error")
    else:
        mensaje = multas_dao.condonar(id_multa, id_usuario(), monto, request.form.get("motivo", "").strip())
        flash(mensaje, "success" if mensaje == "Condonación registrada." else "error")
    return redirect(request.referrer or url_for("multas.multas"))
