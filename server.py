
"""
Servidor HTTP TERMAL
Interconversión neuronal de Celsius, Fahrenheit y Kelvin.
"""

import json
import math
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_DIR = os.path.join(BASE_DIR, "modelos")

if not os.path.isdir(MODEL_DIR):
    MODEL_DIR = os.path.join(BASE_DIR, "modelo")

MODELS = {}

SYMBOLS = {
    "celsius": "°C",
    "fahrenheit": "°F",
    "kelvin": "K"
}

MODEL_FILES = {
    "fahrenheit": "modelo_f.h5",
    "kelvin": "modelo_k.h5",
    "fahrenheit_to_celsius": "modelo_f_a_c.h5",
    "kelvin_to_celsius": "modelo_k_a_c.h5"
}


def to_celsius(value, unit):
    """Convierte cualquier escala a Celsius."""

    if unit == "celsius":
        return value

    if unit == "fahrenheit":
        return (value - 32) * 5 / 9

    if unit == "kelvin":
        return value - 273.15

    raise ValueError("Unidad de origen no válida.")


def from_celsius(celsius, unit):
    """Convierte Celsius a la escala indicada."""

    if unit == "celsius":
        return celsius

    if unit == "fahrenheit":
        return celsius * 9 / 5 + 32

    if unit == "kelvin":
        return celsius + 273.15

    raise ValueError("Unidad de destino no válida.")



def load_model(model_key):
    """Carga y almacena los modelos para evitar recargas."""

    if model_key not in MODEL_FILES:
        raise ValueError("Modelo no válido.")

    if model_key not in MODELS:
        import tensorflow as tf

        class CompatDense(tf.keras.layers.Dense):
            def __init__(self, *args, **kwargs):
                kwargs.pop("quantization_config", None)
                super().__init__(*args, **kwargs)

        filename = MODEL_FILES[model_key]
        model_path = os.path.join(MODEL_DIR, filename)

        if not os.path.isfile(model_path):
            raise FileNotFoundError(
                f"No se encontró el modelo: {model_path}"
            )

        MODELS[model_key] = tf.keras.models.load_model(
            model_path,
            custom_objects={"Dense": CompatDense},
            compile=False
        )

        print(f"[INFO] Modelo cargado: {filename}")

    return MODELS[model_key]



def predict(value, model_key):
    """Realiza una predicción utilizando el modelo indicado."""

    import numpy as np

    model = load_model(model_key)

    values = np.array([[value]], dtype="float32")

    result = model.predict(values, verbose=0)

    return float(result[0][0])


class ConversorHandler(BaseHTTPRequestHandler):

    def _send_json(self, status, payload):
        """Envía una respuesta JSON."""

        body = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )

        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Methods",
            "GET, POST, OPTIONS"
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type"
        )

        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, relative_path, content_type):
        """Sirve los archivos de la interfaz web."""

        path = os.path.join(BASE_DIR, relative_path)

        if not os.path.isfile(path):
            self._send_json(404, {
                "error": f"Archivo no encontrado: {relative_path}"
            })
            return

        with open(path, "rb") as file:
            body = file.read()

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()

        self.wfile.write(body)

    

    def do_OPTIONS(self):

        self.send_response(204)

        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Methods",
            "GET, POST, OPTIONS"
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type"
        )

        self.end_headers()


    def do_GET(self):

        routes = {
            "/": (
                "chat/index.html",
                "text/html; charset=utf-8"
            ),
            "/index.html": (
                "chat/index.html",
                "text/html; charset=utf-8"
            ),
            "/styles.css": (
                "chat/styles.css",
                "text/css; charset=utf-8"
            ),
            "/app.js": (
                "chat/app.js",
                "application/javascript; charset=utf-8"
            )
        }

        if self.path in routes:
            self._serve_static(*routes[self.path])
        else:
            self._send_json(404, {
                "error": "Ruta no encontrada"
            })

    

    def do_POST(self):

        if self.path != "/api/convertir":
            self._send_json(404, {
                "error": "Ruta POST no encontrada"
            })
            return

        try:
            length = int(self.headers.get("Content-Length", 0))

            if length <= 0:
                raise ValueError

            data = json.loads(self.rfile.read(length))

            if not isinstance(data, dict):
                raise ValueError

        except (ValueError, json.JSONDecodeError):
            self._send_json(400, {
                "error": "JSON inválido"
            })
            return

        try:
            value = float(data.get("valor"))

            if not math.isfinite(value):
                raise ValueError

        except (TypeError, ValueError):
            self._send_json(400, {
                "error": '"valor" debe ser un número finito'
            })
            return

        origin = str(
            data.get("origen", "celsius")
        ).lower()

        target = str(
            data.get("destino", "fahrenheit")
        ).lower()

        if origin not in SYMBOLS or target not in SYMBOLS:
            self._send_json(400, {
                "error": "Selecciona Celsius, Fahrenheit o Kelvin."
            })
            return


        try:
            reference_celsius = to_celsius(value, origin)

        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return

        if reference_celsius < -273.15:
            self._send_json(400, {
                "error": "Temperatura inferior al cero absoluto."
            })
            return


        try:

            if origin == target:

                result = value
                celsius = reference_celsius

                method = "Identidad"
                model_name = None

            elif origin == "celsius" and target == "fahrenheit":

                celsius = value

                result = predict(
                    value,
                    "fahrenheit"
                )

                method = "Predicción neuronal"
                model_name = "modelo_f.h5"

            elif origin == "celsius" and target == "kelvin":

                celsius = value

                result = predict(
                    value,
                    "kelvin"
                )

                method = "Predicción neuronal"
                model_name = "modelo_k.h5"

            elif origin == "fahrenheit" and target == "celsius":

                celsius = predict(
                    value,
                    "fahrenheit_to_celsius"
                )

                result = celsius

                method = "Predicción neuronal"
                model_name = "modelo_f_a_c.h5"

            elif origin == "kelvin" and target == "celsius":

                celsius = predict(
                    value,
                    "kelvin_to_celsius"
                )

                result = celsius

                method = "Predicción neuronal"
                model_name = "modelo_k_a_c.h5"

            elif origin == "fahrenheit" and target == "kelvin":

                celsius = predict(
                    value,
                    "fahrenheit_to_celsius"
                )

                result = predict(
                    celsius,
                    "kelvin"
                )

                method = "Predicción neuronal en cadena"

                model_name = (
                    "modelo_f_a_c.h5 + modelo_k.h5"
                )

            elif origin == "kelvin" and target == "fahrenheit":

                celsius = predict(
                    value,
                    "kelvin_to_celsius"
                )

                result = predict(
                    celsius,
                    "fahrenheit"
                )

                method = "Predicción neuronal en cadena"

                model_name = (
                    "modelo_k_a_c.h5 + modelo_f.h5"
                )

            else:
                raise ValueError("Conversión no implementada.")

        except Exception as exc:

            print(f"[ERROR] {exc}")

            self._send_json(500, {
                "error": f"No se pudo realizar la conversión: {exc}"
            })

            return


        formula_reference = from_celsius(
            reference_celsius,
            target
        )

        self._send_json(200, {

            "valor_entrada": value,

            "origen": origin,
            "destino": target,

            "simbolo_origen": SYMBOLS[origin],
            "simbolo": SYMBOLS[target],

            "celsius_equivalente": round(celsius, 6),

            "resultado": round(result, 4),

            "formula_referencia": round(
                formula_reference, 4
            ),

            "metodo": method,

            "modelo": model_name

        })





if __name__ == "__main__":

    host = "localhost"
    port = 8000

    server = HTTPServer(
        (host, port),
        ConversorHandler
    )

    print("=" * 50)
    print(" TERMAL / SISTEMA DE INTERCONVERSIÓN")
    print("=" * 50)

    print(f"[INFO] Servidor: http://{host}:{port}")

    print("[INFO] Modelos disponibles:")

    for filename in MODEL_FILES.values():
        print(f"  - {filename}")

    print("[INFO] Esperando solicitudes...")

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\n[INFO] Servidor detenido.")

    finally:
        server.server_close()

