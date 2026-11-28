import csv
import json
from pathlib import Path

from pydantic import BaseModel
from shapely.geometry import shape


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


class Tramo(BaseModel):
    localidad: str
    corredor: str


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
