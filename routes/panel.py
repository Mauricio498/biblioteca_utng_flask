from flask import Blueprint, render_template

from dao import prestamos_dao
from routes.seguridad import ADMIN, SUPERADMIN, requiere_nivel

panel_bp = Blueprint("panel", __name__)


@panel_bp.route("/panel")
@requiere_nivel(ADMIN, SUPERADMIN)
def tablero():
    prestamos_dao.tareas_diarias()
    return render_template("pages/dashboard.html", active_page="dashboard",
                           page_title="Tablero", datos=prestamos_dao.panel())
