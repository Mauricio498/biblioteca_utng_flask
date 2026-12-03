"""Filtros de Jinja para mostrar fechas y dinero."""
from datetime import date, datetime


def fecha(valor):
    if valor is None:
        return "—"
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%d/%m/%Y")
    return str(valor)[:10]


def fecha_hora(valor):
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    return fecha(valor)


def dinero(valor):
    return f"${(valor or 0):,.2f}"


def registrar_filtros(app):
    app.jinja_env.filters["fecha"] = fecha
    app.jinja_env.filters["fecha_hora"] = fecha_hora
    app.jinja_env.filters["dinero"] = dinero
