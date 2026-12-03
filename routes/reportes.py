from datetime import date, timedelta

from flask import Blueprint, render_template, request

from dao import reportes_dao
from routes.seguridad import ADMIN, SUPERADMIN, requiere_nivel

reportes_bp = Blueprint("reportes", __name__, url_prefix="/reportes")
PERIODOS = ("Dia", "Semana", "Mes")


def _fecha(nombre, defecto):
    try:
        return date.fromisoformat(request.args.get(nombre, ""))
    except ValueError:
        return defecto


@reportes_bp.route("/")
@requiere_nivel(ADMIN, SUPERADMIN)
def reportes():
    hoy = date.today()
    desde = _fecha("desde", hoy - timedelta(days=30))
    hasta = _fecha("hasta", hoy)
    if hasta < desde:
        desde, hasta = hasta, desde
    periodo = request.args.get("periodo", "Dia")
    if periodo not in PERIODOS:
        periodo = "Dia"

    accesos = reportes_dao.accesos(desde, hasta, periodo)
    max_accesos = max([a["conCuenta"] + a["invitados"] for a in accesos] or [1]) or 1
    terminos = reportes_dao.terminos_mas_buscados(desde, hasta)
    max_terminos = max([t["veces"] for t in terminos] or [1])

    return render_template("pages/reports.html", active_page="reports", page_title="Reportes y estadísticas",
                           desde=desde, hasta=hasta, periodo=periodo, periodos=PERIODOS,
                           resumen=reportes_dao.resumen(desde, hasta),
                           accesos=accesos, max_accesos=max_accesos,
                           terminos=terminos, max_terminos=max_terminos,
                           mas_prestados=reportes_dao.materiales_mas_prestados(desde, hasta),
                           acervo=reportes_dao.acervo_por_tipo())
