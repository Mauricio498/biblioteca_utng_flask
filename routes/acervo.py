"""Gestión del acervo (superadministrador): materiales, ejemplares y catálogos."""
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from dao import acervo_dao
from routes.seguridad import ADMIN, SUPERADMIN, id_usuario, requiere_nivel

acervo_bp = Blueprint("acervo", __name__, url_prefix="/acervo")
ESTADOS_EJEMPLAR = ("Disponible", "EnReparacion", "Perdido", "Baja")
TIPOS_ADQUISICION = ("Compra", "Donacion", "Canje")


def _texto(nombre, largo):
    return request.form.get(nombre, "").strip()[:largo]


def _datos_material():
    """Lee y valida el formulario. Regresa (datos, lista_de_errores)."""
    errores = []
    anio = request.form.get("anio", "").strip()
    datos = {
        "titulo": _texto("titulo", 300),
        "isbn": _texto("isbn", 20).replace(" ", "") or None,
        "anio": None,
        "edicion": _texto("edicion", 30) or None,
        "clasificacion": _texto("clasificacion", 60),
        "descripcion": _texto("descripcion", 1000) or None,
        "idTipoMaterial": request.form.get("idTipoMaterial", type=int),
        "categoria": _texto("categoria", 100),
        "editorial": _texto("editorial", 150),
        "autores": [],
    }
    # Autores separados por coma, sin repetir
    for nombre in request.form.get("autores", "").split(","):
        nombre = nombre.strip()[:150]
        if nombre and nombre.lower() not in [a.lower() for a in datos["autores"]]:
            datos["autores"].append(nombre)

    if anio:
        if anio.isdigit() and 1500 <= int(anio) <= 2100:
            datos["anio"] = int(anio)
        else:
            errores.append("El año de publicación no es válido.")
    if not datos["titulo"]:
        errores.append("El título es obligatorio.")
    if not datos["clasificacion"]:
        errores.append("La clasificación es obligatoria (es la ubicación en estantería).")
    if not datos["idTipoMaterial"]:
        errores.append("Selecciona el tipo de material.")
    if not datos["categoria"]:
        errores.append("La categoría es obligatoria.")
    return datos, errores


def _datos_adquisicion():
    errores = []
    try:
        costo = Decimal(request.form.get("costo", "0").strip() or "0").quantize(Decimal("0.01"))
        if costo < 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        costo = Decimal("0")
        errores.append("El costo no es válido.")
    datos = {
        "tipo": request.form.get("tipo", "Compra"),
        "proveedor": _texto("proveedor", 150),
        "costo": costo,
        "etiquetas": _texto("etiquetas", 1000),
        "ubicacion": _texto("ubicacion", 100),
        "idSolicitud": request.form.get("idSolicitud", type=int),
    }
    return datos, errores


def _formulario(material, datos_previos=None, solicitud=None):
    # Valores con los que se llena el formulario
    if datos_previos:
        valores = datos_previos.to_dict()
    elif material:
        valores = {"titulo": material["titulo"], "isbn": material["isbn"], "anio": material["anioPublicacion"],
                   "edicion": material["edicion"], "clasificacion": material["clasificacion"],
                   "descripcion": material["descripcion"], "idTipoMaterial": material["idTipoMaterial"],
                   "categoria": material["categoria"], "editorial": material["editorial"],
                   "autores": material["autores"]}
    elif solicitud:
        valores = {"titulo": solicitud["titulo"], "autores": solicitud["autor"],
                   "editorial": solicitud["editorial"], "idSolicitud": solicitud["idSolicitudAdquisicion"]}
    else:
        valores = {}
    valores = {k: ("" if v is None else str(v)) for k, v in valores.items()}

    return render_template(
        "pages/material_form.html", active_page="catalog",
        page_title="Editar material" if material else "Nuevo material",
        material=material, v=valores, solicitud=solicitud,
        tipos=acervo_dao.tipos(), categorias=acervo_dao.nombres("categorias"),
        editoriales=acervo_dao.nombres("editoriales"), autores=acervo_dao.nombres("autores"),
        aceptadas=acervo_dao.solicitudes_aceptadas(), tipos_adquisicion=TIPOS_ADQUISICION)


# ---------- Detalle ----------

@acervo_bp.route("/material/<int:id_material>")
@requiere_nivel(ADMIN, SUPERADMIN)
def detalle(id_material):
    m = acervo_dao.material(id_material)
    if m is None:
        abort(404)
    ejemplares = acervo_dao.ejemplares(id_material)
    return render_template("pages/material_detail.html", active_page="catalog", page_title=m["titulo"],
                           m=m, ejemplares=ejemplares,
                           adquisiciones=acervo_dao.adquisiciones(id_material),
                           aceptadas=acervo_dao.solicitudes_aceptadas(),
                           siguiente=acervo_dao.siguiente_etiqueta(id_material, ejemplares),
                           estados=ESTADOS_EJEMPLAR, tipos_adquisicion=TIPOS_ADQUISICION)


# ---------- Alta y edición ----------

@acervo_bp.route("/nuevo", methods=["GET", "POST"])
@requiere_nivel(SUPERADMIN)
def nuevo():
    solicitud = None
    id_sol = request.values.get("solicitud", type=int)
    if id_sol:
        solicitud = acervo_dao.solicitud_adquisicion(id_sol)

    if request.method == "GET":
        return _formulario(None, solicitud=solicitud)

    datos, errores = _datos_material()
    adq, errores_adq = _datos_adquisicion()
    errores += errores_adq
    if acervo_dao.isbn_ocupado(datos["isbn"]):
        errores.append("Ese ISBN ya está registrado en otro material.")
    if errores:
        for e in errores:
            flash(e, "error")
        return _formulario(None, request.form, solicitud)

    id_material = acervo_dao.guardar_material(id_usuario(), datos)
    flash("Material registrado.", "success")

    # Si capturaron etiquetas, se registran los ejemplares en la misma operación
    if adq["etiquetas"]:
        r = acervo_dao.registrar_adquisicion(id_usuario(), id_material, adq)
        flash(r["mensaje"], "success" if r.get("idAdquisicion") else "error")
    else:
        flash("Aún no tiene ejemplares: agrégalos abajo para que se pueda prestar.", "error")
    return redirect(url_for("acervo.detalle", id_material=id_material))


@acervo_bp.route("/material/<int:id_material>/editar", methods=["GET", "POST"])
@requiere_nivel(SUPERADMIN)
def editar(id_material):
    m = acervo_dao.material(id_material)
    if m is None or m["estado"] != "Activo":
        abort(404)

    if request.method == "GET":
        return _formulario(m)

    datos, errores = _datos_material()
    if acervo_dao.isbn_ocupado(datos["isbn"], id_material):
        errores.append("Ese ISBN ya está registrado en otro material.")
    if errores:
        for e in errores:
            flash(e, "error")
        return _formulario(m, request.form)

    acervo_dao.guardar_material(id_usuario(), datos, id_material)
    flash("Material actualizado.", "success")
    return redirect(url_for("acervo.detalle", id_material=id_material))


# ---------- Ejemplares ----------

@acervo_bp.route("/material/<int:id_material>/ejemplares", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def agregar_ejemplares(id_material):
    adq, errores = _datos_adquisicion()
    if errores:
        flash(errores[0], "error")
    else:
        r = acervo_dao.registrar_adquisicion(id_usuario(), id_material, adq)
        flash(r["mensaje"], "success" if r.get("idAdquisicion") else "error")
    return redirect(url_for("acervo.detalle", id_material=id_material))


@acervo_bp.route("/ejemplar/<int:id_ejemplar>/estado", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def estado_ejemplar(id_ejemplar):
    mensaje = acervo_dao.cambiar_estado_ejemplar(id_ejemplar, request.form.get("estado", ""), id_usuario())
    flash(mensaje, "success" if mensaje == "Estado actualizado." else "error")
    return redirect(request.referrer or url_for("catalogo.catalogo"))


# ---------- Autores, editoriales y categorías ----------

@acervo_bp.route("/catalogos")
@acervo_bp.route("/catalogos/<clave>")
@requiere_nivel(SUPERADMIN)
def catalogos(clave="autores"):
    if clave not in acervo_dao.CATALOGOS:
        abort(404)
    return render_template("pages/catalogs.html", active_page="catalog", page_title="Autores, editoriales y categorías",
                           clave=clave, catalogos=acervo_dao.CATALOGOS, registros=acervo_dao.listar_catalogo(clave))


@acervo_bp.route("/catalogos/<clave>/agregar", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def agregar_catalogo(clave):
    if clave not in acervo_dao.CATALOGOS:
        abort(404)
    nombre = _texto("nombre", 150)
    if not nombre:
        flash("Escribe un nombre.", "error")
    elif acervo_dao.agregar_a_catalogo(clave, nombre, id_usuario()):
        flash(f"«{nombre}» agregado.", "success")
    else:
        flash(f"«{nombre}» ya existe.", "error")
    return redirect(url_for("acervo.catalogos", clave=clave))


@acervo_bp.route("/catalogos/<clave>/<int:id_registro>/renombrar", methods=["POST"])
@requiere_nivel(SUPERADMIN)
def renombrar_catalogo(clave, id_registro):
    if clave not in acervo_dao.CATALOGOS:
        abort(404)
    nombre = _texto("nombre", 150)
    if not nombre:
        flash("Escribe un nombre.", "error")
    elif acervo_dao.renombrar_en_catalogo(clave, id_registro, nombre, id_usuario()):
        flash("Nombre actualizado.", "success")
    else:
        flash(f"Ya existe otro registro llamado «{nombre}».", "error")
    return redirect(url_for("acervo.catalogos", clave=clave))
