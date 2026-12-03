import secrets

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from dao import usuarios_dao
from routes.seguridad import ADMIN, SUPERADMIN, id_usuario, nivel, requiere_nivel

usuarios_bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")
PERSONAL = (ADMIN, SUPERADMIN)


def _password_temporal():
    # Ej. Utng-4831k2: fácil de dictar en mostrador; el usuario la cambia al entrar
    return f"Utng-{secrets.randbelow(9000) + 1000}{secrets.token_hex(1)}"


def _hash(password):
    return generate_password_hash(password, method="pbkdf2:sha256")


def _datos_formulario():
    return {
        "numeroControl": request.form.get("numeroControl", "").strip(),
        "nombre": request.form.get("nombre", "").strip(),
        "correo": request.form.get("correo", "").strip(),
        "telefono": request.form.get("telefono", "").strip(),
        "idRol": request.form.get("idRol", type=int),
        "idArea": request.form.get("idArea", type=int),
    }


@usuarios_bp.route("/")
@requiere_nivel(*PERSONAL)
def usuarios():
    buscar = request.args.get("buscar", "").strip()
    return render_template("pages/users.html", active_page="users", page_title="Usuarios",
                           usuarios=usuarios_dao.listar(id_usuario(), buscar), buscar=buscar,
                           roles=usuarios_dao.roles_asignables(nivel()), areas=usuarios_dao.areas())


@usuarios_bp.route("/alta", methods=["POST"])
@requiere_nivel(*PERSONAL)
def alta():
    temporal = _password_temporal()
    r = usuarios_dao.alta(id_usuario(), _datos_formulario(), _hash(temporal))
    if r.get("idUsuario"):
        flash(f"{r['mensaje']} Contraseña temporal: {temporal}", "success keep")
    else:
        flash(r["mensaje"], "error")
    return redirect(url_for("usuarios.usuarios"))


@usuarios_bp.route("/<int:id_cuenta>/editar", methods=["GET", "POST"])
@requiere_nivel(*PERSONAL)
def editar(id_cuenta):
    cuenta = usuarios_dao.buscar_por_id(id_cuenta)
    if cuenta is None or cuenta["nivel"] >= nivel():
        abort(404)

    if request.method == "POST":
        mensaje = usuarios_dao.modificar(id_usuario(), id_cuenta, _datos_formulario())
        if mensaje == "Datos actualizados.":
            flash(mensaje, "success")
            return redirect(url_for("usuarios.usuarios"))
        flash(mensaje, "error")
        cuenta = usuarios_dao.buscar_por_id(id_cuenta)

    return render_template("pages/user_edit.html", active_page="users", page_title="Editar usuario",
                           cuenta=cuenta, roles=usuarios_dao.roles_asignables(nivel()),
                           areas=usuarios_dao.areas())


@usuarios_bp.route("/<int:id_cuenta>/restablecer", methods=["POST"])
@requiere_nivel(*PERSONAL)
def restablecer(id_cuenta):
    temporal = _password_temporal()
    mensaje = usuarios_dao.restablecer_password(id_usuario(), id_cuenta, _hash(temporal))
    if mensaje.startswith("Contraseña temporal asignada"):
        flash(f"{mensaje} Nueva contraseña temporal: {temporal}", "success keep")
    else:
        flash(mensaje, "error")
    return redirect(url_for("usuarios.usuarios"))


@usuarios_bp.route("/<int:id_cuenta>/baja", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def baja(id_cuenta):
    mensaje = usuarios_dao.baja(id_usuario(), id_cuenta,
                                request.form.get("motivo", "").strip() or "Sin motivo")
    flash(mensaje, "success" if mensaje == "Usuario dado de baja." else "error")
    return redirect(url_for("usuarios.usuarios"))


@usuarios_bp.route("/<int:id_cuenta>/reactivar", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def reactivar(id_cuenta):
    mensaje = usuarios_dao.reactivar(id_usuario(), id_cuenta)
    flash(mensaje, "success" if mensaje == "Usuario reactivado." else "error")
    return redirect(url_for("usuarios.usuarios"))
