"""Mapa en vivo. Uso: python -m uvicorn mapa.app:app --port 8000"""
import json
import logging
import os
from datetime import datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from shapely.geometry import MultiLineString, shape
from .evidencia import cargar_incidentes, resumen_kpis

load_dotenv()
BASE = Path(__file__).resolve().parent
SEED = BASE.parent / "seed"
DATA = BASE.parent.parent / "data"
TERMINALES = json.loads((SEED / "terminales.json").read_text("utf-8"))
TIPOS = {"boquilleo", "piedras", "seguimiento", "otro", "balanza"}
log = logging.getLogger("mapa")

app = FastAPI(title="Mapa Copiloto Cosecha")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

_reportes: list[dict] = json.loads((SEED / "reportes_seed.json").read_text("utf-8"))
_vistos_api: set = set()  # UUIDs de reportes ya cargados desde SQLite
_cache_antecedentes: dict | None = None
_activa = {"terminal": "COFCO_PGSM", "version": 0, "ruta": None, "cruce": None,
           "evidencia": [], "riesgo_boquilleo": "SIN_DATOS", "estado_stop": None,
           "turno_inicio": None, "procedencia_datos": None}


def _localidades_cruzadas(ruta_geojson: dict) -> list[str]:
    lineas = [feature["geometry"]["coordinates"] for feature in ruta_geojson.get("features", [])
              if feature.get("geometry", {}).get("type") == "LineString"]
    if not lineas:
        return []
    ruta = MultiLineString(lineas)
    limites = json.loads((DATA / "limites.geojson").read_text("utf-8"))
    return sorted({
        feature["properties"]["nam"] for feature in limites["features"]
        if ruta.relate_pattern(shape(feature["geometry"]), "1********")
    })


def _agregar(lat: float, lon: float, tipo: str, origen: str, ts: str | None = None) -> dict:
    nuevo = {"id": max((x["id"] for x in _reportes), default=0) + 1, "lat": lat, "lon": lon,
             "tipo": tipo if tipo in TIPOS else "otro", "origen": origen, "verificado": False,
             "ts": ts or datetime.now().astimezone().isoformat()}
    _reportes.append(nuevo)
    return nuevo


async def _traer_de_api():
    url = os.getenv("API_URL", "http://127.0.0.1:8001").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=2.0) as c:
            r = await c.get(f"{url}/reportes/pendientes", headers={
                "Authorization": f"Bearer {os.getenv('BOT_TOKEN_INTERNO', '')}"})
            r.raise_for_status()
        for x in r.json():
            evento_id = x["evento_id"]
            if evento_id in _vistos_api:
                continue
            _vistos_api.add(evento_id)
            if x.get("lat") is None or x.get("lon") is None:
                continue
            nuevo = _agregar(float(x["lat"]), float(x["lon"]), x.get("tipo", "otro"),
                             x.get("origen", "telegram"), x.get("ts"))
            nuevo.update(evento_id=evento_id, estado=x["estado"],
                         kg_carta=x.get("kg_carta"), kg_balanza=x.get("kg_balanza"),
                         faltante_kg=x.get("faltante_kg"), faltante_pct=x.get("faltante_pct"))
    except Exception as e:
        log.warning("API de reportes no responde: %s", e)


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/antecedentes/rafaela-cofco-pgsm")
async def antecedentes_rafaela_cofco():
    global _cache_antecedentes
    url = os.getenv("API_URL", "http://127.0.0.1:8001").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=3.0) as c:
            respuesta = await c.get(f"{url}/ruta/rafaela-cofco-pgsm")
            respuesta.raise_for_status()
        _cache_antecedentes = {**respuesta.json(), "procedencia_datos": "live"}
        return _cache_antecedentes
    except (httpx.HTTPError, ValueError) as error:
        if _cache_antecedentes:
            return {**_cache_antecedentes, "procedencia_datos": "cache"}
        motor = json.loads((SEED / "motor_COFCO_PGSM.json").read_text("utf-8"))
        publicados = cargar_incidentes()
        ruta_demo = motor["rutas"]["segura"]["ruta_geojson"]
        localidades = _localidades_cruzadas(ruta_demo)
        locales = [{"localidad": x["localidad"], "fecha_hecho": x["fecha_hecho"],
                    "fuente_url": x["fuente_url"], "precision_geografica": x["precision_geografica"],
                    "faltante_kg": x.get("faltante_kg"), "descripcion": x["descripcion"]} for x in publicados
                   if x["precision_geografica"] == "localidad" and x["localidad"] in localidades]
        # El fixture no guarda nombres de calles; no se atribuyen incidentes de corredor.
        tramos = []
        antecedentes = {"antecedentes_locales": locales, "tramos_criticos": tramos,
                        "estado": "CON_ANTECEDENTES" if locales else "SIN_DATOS"}
        return {"geometria": ruta_demo,
                "antecedentes": antecedentes,
                "localidades_coincidentes": localidades,
                "procedencia_datos": "demo_local",
                "detalle_fallback": f"Backend no disponible; se muestra una ruta de demo local: {error}"}


@app.get("/api/limites")
def limites():
    return FileResponse(DATA / "limites.geojson", media_type="application/geo+json")


@app.get("/api/config")
def config():
    return {"carto_key": os.getenv("CARTO_KEY", ""), "terminales": TERMINALES}


@app.get("/api/evidencia")
def evidencia():
    return cargar_incidentes()


@app.get("/api/kpis")
def kpis():
    return resumen_kpis(_reportes, cargar_incidentes())


@app.get("/api/rutas/{terminal}")
def rutas(terminal: str):
    if terminal not in TERMINALES:
        raise HTTPException(404, "Terminal desconocida")
    return json.loads((SEED / f"motor_{terminal}.json").read_text("utf-8"))


@app.get("/api/activa")
def ver_activa():
    return _activa


@app.post("/api/activa")
def cambiar_activa(t: str, datos: dict | None = Body(None)):
    if t not in TERMINALES:
        raise HTTPException(404, "Terminal desconocida")
    datos = datos or {}
    _activa.update(terminal=t, version=_activa["version"] + 1,
                   **{campo: datos.get(campo) for campo in
                      ("ruta", "cruce", "consulta", "salida", "llegada", "ejemplo", "fallida",
                       "evidencia", "riesgo_boquilleo", "estado_stop", "turno_inicio",
                       "procedencia_datos")})
    return _activa


@app.get("/api/reportes")
async def reportes(desde: int = Query(0, ge=0)):
    await _traer_de_api()
    return [x for x in _reportes if x["id"] > desde]


@app.post("/api/demo/reporte")
def demo_reporte(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180),
                 tipo: str = "boquilleo", origen: str = "demo"):
    return _agregar(lat, lon, tipo, origen if origen in {"telegram", "jurado"} else "demo")
