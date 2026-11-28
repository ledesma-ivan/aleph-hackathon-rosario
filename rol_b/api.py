"""Router de Rol B: POST /salida. Se monta en reportes.py con app.include_router."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .ruta import RutaNoDisponible
from .salida import calcular_salida

router = APIRouter(tags=["Rol B - hora de salida"])


class EntradaSalida(BaseModel):
    origen: str | list[float] = Field(description="Nombre o [lat, lon]")
    terminal: str = Field(description="ID del catálogo compartido")
    turno_inicio: str = Field(examples=["2026-11-28T14:00:00-03:00"])
    turno_fin: str = Field(examples=["2026-11-28T16:00:00-03:00"])
    margen_demora_min: int = Field(ge=0, examples=[30])
    hora_salida_probada: str | None = Field(default=None, examples=["2026-11-28T12:45:00-03:00"])
    tiempo_viaje_min_opcional: int | None = Field(default=None, gt=0, examples=[90])


@router.post("/salida")
def salida(entrada: EntradaSalida):
    try:
        return calcular_salida(entrada.model_dump())
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except RutaNoDisponible as error:
        raise HTTPException(502, f"{error}; reintentar o enviar tiempo_viaje_min_opcional") from error
