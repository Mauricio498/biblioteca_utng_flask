from db import consultar, consultar_uno

_RANGO = "@desde = ?, @hasta = ?"


def resumen(desde, hasta):
    return consultar_uno(f"SET NOCOUNT ON; EXEC SP_ResumenRango {_RANGO}", (desde, hasta))


def accesos(desde, hasta, periodo):
    return consultar(f"SET NOCOUNT ON; EXEC SP_AccesosPorPeriodo {_RANGO}, @periodo = ?",
                     (desde, hasta, periodo))


def terminos_mas_buscados(desde, hasta, limite=10):
    return consultar(f"SET NOCOUNT ON; EXEC SP_TerminosMasBuscados {_RANGO}, @limite = ?",
                     (desde, hasta, limite))


def materiales_mas_prestados(desde, hasta, limite=10):
    return consultar(f"SET NOCOUNT ON; EXEC SP_MaterialesMasPrestados {_RANGO}, @limite = ?",
                     (desde, hasta, limite))


def acervo_por_tipo():
    return consultar("SET NOCOUNT ON; EXEC SP_AcervoPorTipo")
