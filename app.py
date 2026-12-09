import os

import pyodbc
from dotenv import load_dotenv
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

load_dotenv()

from routes import registrar_rutas           # noqa: E402
from routes.seguridad import usuario_actual  # noqa: E402
from routes.formato import registrar_filtros # noqa: E402

app = Flask(__name__)

# Toma la clave de las variables de entorno (Render o .env)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise RuntimeError("Falta configurar la variable de entorno SECRET_KEY")

CSRFProtect(app)

registrar_rutas(app)
registrar_filtros(app)


@app.context_processor
def datos_globales():
    return {"usuario": usuario_actual()}


@app.errorhandler(pyodbc.Error)
def error_base(error):
    app.logger.exception("Error de base de datos")
    return render_template("error.html"), 503


@app.errorhandler(404)
def no_encontrado(error):
    return render_template("pages/not_found.html"), 404


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    modo_debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=puerto, debug=modo_debug)
