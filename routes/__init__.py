from routes.auth import auth_bp
from routes.panel import panel_bp
from routes.catalogo import catalogo_bp
from routes.acervo import acervo_bp
from routes.prestamos import prestamos_bp
from routes.usuarios import usuarios_bp
from routes.multas import multas_bp
from routes.adquisiciones import adquisiciones_bp
from routes.reportes import reportes_bp
from routes.mi_cuenta import mi_cuenta_bp


def registrar_rutas(app):
    for bp in (auth_bp, panel_bp, catalogo_bp, acervo_bp, prestamos_bp, usuarios_bp,
               multas_bp, adquisiciones_bp, reportes_bp, mi_cuenta_bp):
        app.register_blueprint(bp)
