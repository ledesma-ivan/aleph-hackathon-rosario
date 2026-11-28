import json
from urllib.error import URLError
from urllib.request import urlopen
import os
from pathlib import Path
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse
from evidencia import antecedentes, cruce_geografico

from rol_b.api import router as router_salida

app = FastAPI(title="Copiloto de Bajada a Puerto")
app.include_router(router_salida)

ESTADO_REPORTE_PENDIENTE = "PENDIENTE_DE_VERIFICACION"


def _ruta_base_reportes() -> str:
    return os.getenv("REPORTES_DB", str(Path(__file__).with_name("reportes.sqlite3")))


def _inicializar_reportes(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE IF NOT EXISTS reportes (
        evento_id TEXT PRIMARY KEY,
        corredor TEXT NOT NULL DEFAULT '',
        tipo TEXT NOT NULL,
        recibido_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    columnas = {fila[1] for fila in db.execute("PRAGMA table_info(reportes)")}
    nuevas = {
        "lat": "REAL",
        "lon": "REAL",
        "origen": "TEXT NOT NULL DEFAULT 'bot'",
        "usuario": "TEXT",
        "ts": "TEXT",
        "estado": f"TEXT NOT NULL DEFAULT '{ESTADO_REPORTE_PENDIENTE}'",
        "kg_carta": "INTEGER",
        "kg_balanza": "INTEGER",
        "faltante_kg": "INTEGER",
        "faltante_pct": "REAL",
    }
    for nombre, declaracion in nuevas.items():
        if nombre not in columnas:
            db.execute(f"ALTER TABLE reportes ADD COLUMN {nombre} {declaracion}")


def _validar_credencial_bot(authorization: str) -> None:
    token = os.environ.get("BOT_TOKEN_INTERNO")
    if not token or not secrets.compare_digest(
        authorization.encode(), f"Bearer {token}".encode()
    ):
        raise HTTPException(401, "Credencial del bot requerida")


@app.get("/mapa", response_class=FileResponse)
def mapa():
    return FileResponse(Path(__file__).with_name("mapa.html"))


@app.get("/mapa/limites", response_class=FileResponse)
def limites_mapa():
    return FileResponse(Path(__file__).parent / "data" / "limites.geojson", media_type="application/geo+json")


@app.get("/reportes/pendientes")
def pendientes(authorization: str = Header(default="")):
    _validar_credencial_bot(authorization)
    with closing(sqlite3.connect(_ruta_base_reportes())) as db, db:
        _inicializar_reportes(db)
        filas = db.execute("""SELECT evento_id, tipo, estado, lat, lon, origen,
            COALESCE(ts, strftime('%Y-%m-%dT%H:%M:%SZ', recibido_utc)),
            kg_carta, kg_balanza, faltante_kg, faltante_pct FROM reportes
            WHERE estado = ? ORDER BY rowid DESC LIMIT 50""",
                           (ESTADO_REPORTE_PENDIENTE,))
        return [{"evento_id": evento, "tipo": tipo, "estado": estado,
                "lat": lat, "lon": lon, "origen": origen, "ts": ts,
                "kg_carta": kg_carta, "kg_balanza": kg_balanza,
                "faltante_kg": faltante, "faltante_pct": porcentaje}
                for evento, tipo, estado, lat, lon, origen, ts, kg_carta, kg_balanza,
                faltante, porcentaje in filas]


@app.get("/ruta/rafaela-cofco-pgsm")
def ruta_rafaela():
    # Centro de Rafaela y muelle COFCO PGSM del registro nacional de puertos.
    url = ("https://router.project-osrm.org/route/v1/driving/"
           "-61.4917,-31.2503;-60.723444,-32.694889"
           "?overview=full&geometries=geojson&steps=true")
    try:
        with urlopen(url, timeout=20) as respuesta:
            datos = json.load(respuesta)
    except (URLError, TimeoutError, ValueError) as error:
        raise HTTPException(502, "OSRM no respondió con una ruta válida") from error
    if not datos.get("routes"):
        raise HTTPException(502, "OSRM no encontró recorrido")
    ruta = datos["routes"][0]
    vias = []
    for paso in ruta["legs"][0]["steps"]:
        via = paso.get("ref") or paso["name"]
        if via and (not vias or via != vias[-1]):
            vias.append(via)
    return {"perfil": "automóvil", "destino_referencia": "muelle COFCO PGSM",
            "antecedentes": cruce_geografico(ruta),
            "acceso_camiones": {
                "destino": "playa COFCO PGSM",
                "vias_publicadas": ["Bulevar América", "Vucetich"],
                "fuente": "https://www.mpgsm.gob.ar/de-grandis-abordo-la-logistica-de-ingreso-y-egreso-de-camiones-en-puerto-de-cara-a-la-cosecha-gruesa/",
                "porton_verificado": False,
                "ruta_pesada_validada": False,
            },
            "distancia_km": ruta["distance"] / 1000, "duration": ruta["duration"], "vias": vias,
            "geometria": ruta["geometry"], "ajustes_a_red": datos["waypoints"]}


app.post("/ruta/antecedentes")(antecedentes)


class Reporte(BaseModel):
    evento_id: UUID
    corredor: str | None = Field(default=None, min_length=1, max_length=80, pattern=r"\S")
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    tipo: Literal["ataque", "zona_oscura", "boquilleo", "piedras", "seguimiento", "otro"]
    origen: str = Field(default="telegram", min_length=1, max_length=30)
    usuario: str | None = Field(default=None, max_length=80)
    ts: datetime | None = None


@app.post("/reportes")
def recibir(reporte: Reporte, authorization: str = Header(default="")):
    _validar_credencial_bot(authorization)

    if (reporte.lat is None) != (reporte.lon is None):
        raise HTTPException(422, "lat y lon deben enviarse juntas")

    datos = (str(reporte.evento_id), (reporte.corredor or "").strip(), reporte.tipo,
             reporte.lat, reporte.lon, reporte.origen, reporte.usuario,
             reporte.ts.isoformat() if reporte.ts else None)
    with closing(sqlite3.connect(_ruta_base_reportes())) as db, db:
        _inicializar_reportes(db)
        db.execute("""INSERT INTO reportes
            (evento_id, corredor, tipo, lat, lon, origen, usuario, ts)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(evento_id) DO NOTHING""", datos)
        guardado = db.execute("""SELECT corredor, tipo, lat, lon FROM reportes
            WHERE evento_id = ?""", datos[:1]).fetchone()
        if guardado != datos[1:5]:
            raise HTTPException(409, "El identificador ya corresponde a otro reporte")
    return {"evento_id": reporte.evento_id, "estado": "RECIBIDO"}


class ReporteBalanza(BaseModel):
    evento_id: UUID
    kg_carta: int = Field(gt=0, le=100000)
    kg_balanza: int = Field(gt=0, le=100000)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    origen: str = Field(default="telegram", min_length=1, max_length=30)


@app.post("/reportes/balanza")
def recibir_balanza(reporte: ReporteBalanza, authorization: str = Header(default="")):
    _validar_credencial_bot(authorization)
    if (reporte.lat is None) != (reporte.lon is None):
        raise HTTPException(422, "lat y lon deben enviarse juntas")
    faltante = max(0, reporte.kg_carta - reporte.kg_balanza)
    porcentaje = faltante * 100 / reporte.kg_carta
    with closing(sqlite3.connect(_ruta_base_reportes())) as db, db:
        _inicializar_reportes(db)
        db.execute("""INSERT INTO reportes
            (evento_id, corredor, tipo, lat, lon, origen, kg_carta, kg_balanza,
             faltante_kg, faltante_pct)
            VALUES (?, '', 'balanza', ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(evento_id) DO NOTHING""",
            (str(reporte.evento_id), reporte.lat, reporte.lon, reporte.origen,
             reporte.kg_carta, reporte.kg_balanza, faltante, porcentaje))
        guardado = db.execute("SELECT kg_carta, kg_balanza FROM reportes WHERE evento_id = ?",
                              (str(reporte.evento_id),)).fetchone()
        if guardado != (reporte.kg_carta, reporte.kg_balanza):
            raise HTTPException(409, "El identificador ya corresponde a otro reporte")
    return {"evento_id": reporte.evento_id, "estado": "RECIBIDO",
            "faltante_kg": faltante, "faltante_pct": porcentaje}
