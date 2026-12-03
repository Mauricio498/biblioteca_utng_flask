from flask import Blueprint, render_template, request, redirect, url_for, flash

main_bp = Blueprint("main", __name__)

PAGES = {
    "dashboard": {"title": "Tablero", "template": "pages/dashboard.html"},
    "catalog": {"title": "Acervo", "template": "pages/catalog.html"},
    "loans": {"title": "Préstamos y devoluciones", "template": "pages/loans.html"},
    "users": {"title": "Usuarios", "template": "pages/users.html"},
    "fines": {"title": "Multas y pagos", "template": "pages/fines.html"},
    "requests": {"title": "Solicitudes de adquisición", "template": "pages/requests.html"},
    "reports": {"title": "Reportes y estadísticas", "template": "pages/reports.html"},
}

@main_bp.route("/")
def index():
    return render_template("auth/login.html")

@main_bp.route("/demo/entrar", methods=["POST"])
def demo_login():
    username = request.form.get("username", "").strip()
    if not username:
        flash("Escribe un usuario para continuar con la demostración.", "error")
        return redirect(url_for("main.index"))
    # Solo demostración: no se autentica ni se crea una sesión real.
    return redirect(url_for("main.page", page="dashboard", demo_user=username))

@main_bp.route("/demo/invitado")
def guest():
    return redirect(url_for("main.page", page="catalog", demo_user="Invitado"))

@main_bp.route("/vistas/<page>")
def page(page):
    config = PAGES.get(page)
    if config is None:
        return render_template("pages/not_found.html"), 404
    return render_template(
        config["template"],
        active_page=page,
        page_title=config["title"],
        demo_user=request.args.get("demo_user", "Usuario de demostración"),
        demo_mode=True,
    )

@main_bp.route("/demo/validar", methods=["POST"])
def validate_demo_form():
    # No guarda información. Solo devuelve un mensaje de validación.
    form_name = request.form.get("form_name", "Formulario")
    flash(f"{form_name}: validación de demostración completada. No se guardaron datos.", "success")
    return redirect(request.referrer or url_for("main.index"))
