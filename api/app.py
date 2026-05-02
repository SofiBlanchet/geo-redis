from flask import Flask, request, jsonify
from flask_cors import CORS
from redis import Redis
import os

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}}) 

host_redis = os.getenv('REDIS_HOST', 'localhost')
r = Redis(host=host_redis, port=6379, decode_responses=True)


GRUPOS_PERMITIDOS = ["cervecerias", "universidades", "farmacias", "emergencias", "supermercados"]

@app.route('/')
def home():
    return jsonify({
        "status": "online",
        "mensaje": "API Geo-Turismo (TP Redis)",
        "grupos_disponibles": GRUPOS_PERMITIDOS
    })

@app.route('/agregar', methods=['POST'])
def agregar_lugar():
    data = request.json
    grupo = data.get('grupo').lower()
    nombre = data.get('nombre')
    lon = data.get('lon')
    lat = data.get('lat')

    if grupo not in GRUPOS_PERMITIDOS:
        return jsonify({"error": "Grupo no valido"}), 400

    r.geoadd(grupo, (lon, lat, nombre))
    return jsonify({"status": "ok", "mensaje": f"{nombre} guardado en {grupo}"})

@app.route('/buscar', methods=['GET'])
def buscar_cercanos():
    grupo = request.args.get('grupo').lower()
    lon = float(request.args.get('lon'))
    lat = float(request.args.get('lat'))

    if grupo not in GRUPOS_PERMITIDOS:
        return jsonify({"error": "Grupo no valido"}), 400

    puntos = r.georadius(grupo, lon, lat, 5, unit='km', withdist=True)

    resultado = []
    for p in puntos:
        resultado.append({
            "nombre": p[0],
            "distancia_km": round(p[1], 2)
        })

    return jsonify({
        "ubicacion_usuario": {"lat": lat, "lon": lon},
        "radio_busqueda": "5km",
        "resultados": resultado
    })

@app.route('/distancia', methods=['GET'])
def obtener_distancia():
    grupo = request.args.get('grupo').lower()
    nombre_lugar = request.args.get('lugar')
    u_lon = float(request.args.get('lon'))
    u_lat = float(request.args.get('lat'))

    r.geoadd(grupo, (u_lon, u_lat, "TEMP_USER"))
    dist = r.geodist(grupo, nombre_lugar, "TEMP_USER", unit='km')
    r.zrem(grupo, "TEMP_USER")

    if dist is None:
        return jsonify({"error": "Lugar no encontrado"}), 404

    return jsonify({
        "lugar": nombre_lugar,
        "distancia_exacta_km": round(float(dist), 2)
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)