"""Sesión y permisos por nivel de rol.

nivel 3 = SuperAdministrador, 2 = Administrador, 1 = Profesor / Estudiante / Estadía,
0 = Invitado (sin cuenta).
"""
from functools import wraps

from flask import flash, redirect, session, url_for

SUPERADMIN = 3
ADMIN = 2
USUARIO = 1
INVITADO = 0


def usuario_actual():
    return session.get("usuario")


def iniciar_sesion(fila):
    session.clear()
    session["usuario"] = {
        "idUsuario": fila["idUsuario"],
        "numeroControl": fila["numeroControl"],
        "nombre": fila["nombre"],
        "rol": fila["rol"],
        "nivel": int(fila["nivel"]),
    }


def iniciar_sesion_invitado():
    session.clear()
    session["usuario"] = {"idUsuario": None, "numeroControl": None,
                          "nombre": "Invitado", "rol": "Invitado", "nivel": INVITADO}


def requiere_nivel(*niveles):
    """Permite la vista solo a los niveles indicados. Sin argumentos: cualquier sesión."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            u = usuario_actual()
            if u is None:
                flash("Inicia sesión para continuar.", "error")
                return redirect(url_for("auth.login"))
            if session.get("debe_cambiar_password"):
                return redirect(url_for("auth.cambiar_password"))
            if niveles and u["nivel"] not in niveles:
                flash("No tienes permiso para entrar a esa sección.", "error")
                return redirect(url_for("auth.inicio_por_rol"))
            return vista(*args, **kwargs)
        return envoltura
    return decorador


def id_usuario():
    return usuario_actual()["idUsuario"]


def nivel():
    u = usuario_actual()
    return u["nivel"] if u else None
