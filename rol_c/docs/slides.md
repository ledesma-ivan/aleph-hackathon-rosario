---
marp: true
paginate: true
---

# 🚛 Copiloto Cosecha

**A qué hora salir para llegar a tu turno**

Aleph Hackathon Rosario · Track Logística

---

## El problema

- El Stop 5.0 asigna el turno de descarga.
- No se puede entrar al anillo de 30 km más de 2 horas antes.
- El chofer igual tiene que decidir **a qué hora salir**.
- Y en el camino hay robos de cereal.

---

## Un caso publicado

**5.360 kg** de cereal faltante
Autopista Rosario–Santa Fe, Pueblo Andino · 29/08/2026

[Fuente: SL24](https://sl24.com.ar/a-dias-del-caso-del-camionero-que-mato-a-un-ladron-otro-ataque-en-la-autopista-termino-con-mas-de-5-toneladas-de-cereal-robadas/)

---

## Qué hace hoy

1. En Telegram elegís pueblo y terminal, y el turno en dos pasos: **día** (Mañana) y **franja** (06–08).
2. Te dice la hora de salida, el cruce estimado del anillo y la llegada.
3. Te puede avisar cuando llega la hora.
4. Reportás un ataque y aparece en el mapa, **sin verificar**.
5. El mapa muestra la hora de salida, la ruta y robos publicados.

---

## Demo

---

## Lo que todavía no hace

- **No calcula riesgo:** el bot dice SIN DATOS.
- **No propone otra ruta** ni paradas seguras.
- El tiempo es de **auto**, no de camión.
- Solo **COFCO PGSM**.
- El convoy es **simulado**.
- Los avisos de salida se pierden al reiniciar el bot (los reportes quedan guardados).

---

## Qué es real y qué es simulado

| Real | Estimado o limitado | Simulado |
|---|---|---|
| Ruta de OSRM | Tiempo de auto | Convoy |
| Regla Stop del anillo | Cruce del anillo | Datos de ejemplo (rotulados) |
| 3 robos publicados | Ubicados en cada localidad | Reporte de respaldo (tecla R) |

---

## ¿Quién paga?

**Todavía no lo validamos.**

Hipótesis para probar: quien pierde cuando falta cereal o se pierde un turno
(transportista, acopio o aseguradora).

Siguiente paso: preguntarles a ellos.

---

## Qué sigue

- Medir tiempos reales de camión.
- Sumar hechos con fuente hasta poder estimar riesgo por tramo.
- Guardar los reportes y avisar a quienes vienen atrás.
- Validar con choferes y definir quién paga.

---

# Llegá a puerto con toda la carga
