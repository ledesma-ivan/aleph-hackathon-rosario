import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = Path(__file__).resolve().parent.parent / "seed"
TERMINALES_DATA = json.loads((SEED / "terminales.json").read_text(encoding="utf-8"))
# Texto del botón -> código de terminal
# Solo se ofrece la terminal que el motor calcula
TERMINALES = {f"🏭 {TERMINALES_DATA[k]['nombre']}": k for k in ("COFCO_PGSM",)}
# Texto del botón -> (lat, lon) aproximado del centro de cada localidad
LOCALIDADES = {
    "🏘️ Rafaela": (-31.2503, -61.4917),
    "🏘️ Casilda": (-33.0442, -61.1681),
    "🏘️ Venado Tuerto": (-33.7456, -61.9688),
    "🏘️ Cañada de Gómez": (-32.8164, -61.3949),
    "🏘️ Marcos Juárez": (-32.6978, -62.1062),
    "🏘️ Pergamino": (-33.8895, -60.5736),
}

AR = timezone(timedelta(hours=-3))
INICIOS = range(6, 23, 2)  # franjas de 2 h entre las 06 y las 24
ANTICIPACION = timedelta(hours=2)  # para que la hora de salida no quede en el pasado


def ahora() -> datetime:
    return datetime.now(AR)


def franjas(momento: datetime | None = None) -> dict[str, tuple[str, str]]:
    """Todas las franjas de hoy (a las que se llega) y de mañana: botón -> (inicio, fin)."""
    prueba = os.getenv("TURNO_PRUEBA", "") if momento is None else ""
    momento = momento or ahora()
    res: dict[str, tuple[str, str]] = {}
    if prueba:  # turno fijo de hoy para pruebas del equipo, p. ej. TURNO_PRUEBA=14-16
        ini, fin = (momento.replace(hour=int(h), minute=0, second=0, microsecond=0)
                    for h in prueba.split("-"))
        res[f"🕑 Prueba {ini:%H}–{fin:%H}"] = (ini.isoformat(), fin.isoformat())
    dia = momento.replace(hour=0, minute=0, second=0, microsecond=0)
    for offset, nombre in enumerate(("Hoy", "Mañana")):
        for h in INICIOS:
            ini = dia + timedelta(days=offset, hours=h)
            if ini >= momento + ANTICIPACION:
                texto = f"{'🕑' if offset == 0 else '🌅'} {nombre} {h:02d}–{h + 2:02d}"
                res[texto] = (ini.isoformat(), (ini + timedelta(hours=2)).isoformat())
    return res


REDONDEO = timedelta(seconds=2)


def hhmm(iso: str | None) -> str:
    if not iso:
        return "?"
    try:
        return (datetime.fromisoformat(iso) + REDONDEO).strftime("%H:%M")
    except ValueError:
        return iso


def dia_hora(iso: str | None, momento: datetime | None = None) -> str:
    """'hoy 11:40', 'mañana 05:10' o '30/11 05:10'."""
    if not iso:
        return "?"
    d = (datetime.fromisoformat(iso) + REDONDEO).astimezone(AR)
    dias = (d.date() - (momento or ahora()).date()).days
    nombre = {-1: "ayer", 0: "hoy", 1: "mañana"}.get(dias, f"{d:%d/%m}")
    return f"{nombre} {d:%H:%M}"
