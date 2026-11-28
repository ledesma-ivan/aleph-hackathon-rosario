import csv
import json
from urllib.error import URLError
from urllib.request import urlopen
import os
from pathlib import Path
import secrets
import sqlite3
from contextlib import closing
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from shapely.geometry import shape

from rol_b.api import router as router_salida

app = FastAPI(title="Copiloto de Bajada a Puerto")
app.include_router(router_salida)


def cruce_geografico(ruta):
    carpeta = Path(__file__).parent / "data"
    limites = json.loads((carpeta / "limites.geojson").read_text(encoding="utf-8"))
    linea = shape(ruta["geometry"])
    tramos = []
    for limite in limites["features"]:
        poligono = shape(limite["geometry"])
        if not linea.relate_pattern(poligono, "1********"):
            continue
        localidad = limite["properties"]["nam"]
        tramos.append(Tramo(localidad=localidad, corredor=""))
        for paso in ruta["legs"][0]["steps"]:
            if paso["name"] and shape(paso["geometry"]).relate_pattern(poligono, "1********"):
                tramos.append(Tramo(localidad=localidad, corredor=paso["name"]))
    resultado = antecedentes(tramos)
    for casos in resultado.values():
        for caso in casos:
            caso["fuente_cartografica"] = limites["fuente"]
    return {**resultado, "estado": "CON_ANTECEDENTES" if any(resultado.values()) else "SIN_DATOS",
            "localidades_coincidentes": sorted({t.localidad for t in tramos}),
            "fuente_cartografica": limites["fuente"]}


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


class Tramo(BaseModel):
    localidad: str
    corredor: str


@app.post("/ruta/antecedentes")
def antecedentes(tramos: list[Tramo]):
    recorrido = {(t.localidad.strip().casefold(), t.corredor.strip().casefold()) for t in tramos}
    localidades = {localidad for localidad, _ in recorrido}
    resultado = {"tramos_criticos": [], "antecedentes_locales": []}
    archivo = Path(__file__).parent / "data" / "incidentes.csv"
    with archivo.open(encoding="utf-8", newline="") as fuente:
        for caso in csv.DictReader(fuente):
            localidad = caso["localidad"].casefold()
            if localidad not in localidades:
                continue
            if caso["precision_geografica"] == "corredor":
                if (localidad, caso["corredor"].casefold()) in recorrido:
                    resultado["tramos_criticos"].append(caso)
            else:
                resultado["antecedentes_locales"].append(caso)
    return resultado


class Reporte(BaseModel):
    evento_id: UUID
    corredor: str = Field(min_length=1, max_length=80, pattern=r"\S")
    tipo: Literal["ataque", "zona_oscura"]


@app.post("/reportes")
def recibir(reporte: Reporte, authorization: str = Header(default="")):
    token = os.environ.get("BOT_TOKEN_INTERNO")
    if not token or not secrets.compare_digest(
        authorization.encode(), f"Bearer {token}".encode()
    ):
        raise HTTPException(401, "Credencial del bot requerida")

    datos = (str(reporte.evento_id), reporte.corredor.strip(), reporte.tipo)
    with closing(sqlite3.connect(os.getenv("REPORTES_DB", "reportes.sqlite3"))) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS reportes (
            evento_id TEXT PRIMARY KEY, corredor TEXT NOT NULL, tipo TEXT NOT NULL,
            recibido_utc TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        db.execute("""INSERT INTO reportes (evento_id, corredor, tipo)
            VALUES (?, ?, ?) ON CONFLICT(evento_id) DO NOTHING""", datos)
        guardado = db.execute(
            "SELECT corredor, tipo FROM reportes WHERE evento_id = ?", datos[:1]
        ).fetchone()
        if guardado != datos[1:]:
            raise HTTPException(409, "El identificador ya corresponde a otro reporte")
    return {"evento_id": reporte.evento_id, "estado": "RECIBIDO"}
