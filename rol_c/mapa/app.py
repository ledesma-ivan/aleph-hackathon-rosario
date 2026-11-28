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

load_dotenv()
BASE = Path(__file__).resolve().parent
SEED = BASE.parent / "seed"
TERMINALES = json.loads((SEED / "terminales.json").read_text("utf-8"))
TIPOS = {"boquilleo", "piedras", "seguimiento", "otro"}
log = logging.getLogger("mapa")

app = FastAPI(title="Mapa Copiloto Cosecha")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

_reportes: list[dict] = json.loads((SEED / "reportes_seed.json").read_text("utf-8"))
_vistos_api: set = set()  # ids de la API del rol A ya copiados
_activa = {"terminal": "COFCO_PGSM", "version": 0, "ruta": None, "cruce": None}


def _agregar(lat: float, lon: float, tipo: str, origen: str, ts: str | None = None) -> dict:
    nuevo = {"id": max((x["id"] for x in _reportes), default=0) + 1, "lat": lat, "lon": lon,
             "tipo": tipo if tipo in TIPOS else "otro", "origen": origen, "verificado": False,
             "ts": ts or datetime.now().astimezone().isoformat()}
    _reportes.append(nuevo)
    return nuevo


async def _traer_de_api():
    url = os.getenv("API_URL", "http://127.0.0.1:8002").rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=2.0) as c:
            r = await c.get(f"{url}/reportes", params={"desde": max(_vistos_api, default=0)})
            r.raise_for_status()
        for x in r.json():
            if x["id"] not in _vistos_api:
                _vistos_api.add(x["id"])
                _agregar(float(x["lat"]), float(x["lon"]), x.get("tipo", "otro"),
                         x.get("origen", "telegram"), x.get("ts"))
    except Exception as e:
        log.warning("API de reportes no responde: %s", e)


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/config")
def config():
    return {"carto_key": os.getenv("CARTO_KEY", ""), "terminales": TERMINALES}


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
                      ("ruta", "cruce", "consulta", "salida", "llegada", "ejemplo", "fallida")})
    return _activa


@app.get("/api/reportes")
async def reportes(desde: int = Query(0, ge=0)):
    if os.getenv("MODO_DEMO", "1") != "1":
        await _traer_de_api()
    return [x for x in _reportes if x["id"] > desde]


@app.post("/api/demo/reporte")
def demo_reporte(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180),
                 tipo: str = "boquilleo", origen: str = "demo"):
    return _agregar(lat, lon, tipo, origen if origen in {"telegram", "jurado"} else "demo")
