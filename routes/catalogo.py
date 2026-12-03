from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao import catalogo_dao, prestamos_dao
from routes.seguridad import ADMIN, SUPERADMIN, USUARIO, id_usuario, nivel, requiere_nivel

catalogo_bp = Blueprint("catalogo", __name__)


@catalogo_bp.route("/acervo")
@requiere_nivel()
def catalogo():
    termino = request.args.get("termino", "").strip()
    tipo = request.args.get("tipo", "").strip()

    materiales = catalogo_dao.buscar(termino, tipo)
    if termino:
        catalogo_dao.registrar_busqueda(id_usuario(), termino, len(materiales))

    ejemplares = {}
    if nivel() in (ADMIN, SUPERADMIN):
        ejemplares = catalogo_dao.ejemplares_disponibles([m["idMaterial"] for m in materiales])

    return render_template("pages/catalog.html", active_page="catalog", page_title="Acervo",
                           materiales=materiales, ejemplares=ejemplares,
                           tipos=catalogo_dao.tipos_material(), termino=termino, tipo=tipo)


@catalogo_bp.route("/acervo/<int:id_material>/solicitar", methods=["POST"])
@requiere_nivel(USUARIO)
def solicitar(id_material):
    r = prestamos_dao.solicitar(id_usuario(), id_material)
    flash(r["mensaje"], "success" if r.get("idSolicitud") else "error")
    return redirect(request.referrer or url_for("catalogo.catalogo"))


@catalogo_bp.route("/acervo/<int:id_material>/baja", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def baja(id_material):
    mensaje = catalogo_dao.baja_material(id_material, id_usuario())
    flash(mensaje, "success" if mensaje == "Material dado de baja." else "error")
    return redirect(request.referrer or url_for("catalogo.catalogo"))
