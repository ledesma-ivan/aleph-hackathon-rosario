# Copiloto Cosecha · bot de Telegram y mapa en vivo

Ayuda al camionero que baja con grano a decidir a qué hora salir para llegar a su turno del Stop 5.0. Prototipo de hackatón.

## Qué hace hoy

- Se elige pueblo (o ubicación) y terminal, y después el turno en dos pasos: **día** (Hoy o Mañana) y **franja** de 2 horas. "Hoy" aparece solo si queda alguna franja.
- Muestra la hora de salida, el cruce estimado del anillo de 30 km, el rango de llegada y el estado del turno.
- El mapa destaca en grande la hora de salida de la última consulta, con un código que coincide con el del mensaje del bot.
- Avisa si la hora ideal ya pasó.
- Puede enviar un aviso a la hora de salir.
- Recibe reportes y los muestra en el mapa como **sin verificar**.
- El mapa muestra la ruta calculada, el anillo y robos publicados con su fuente.

## Límites

- **Riesgo:** no se calcula. El bot muestra SIN DATOS.
- **No hay** ruta alternativa ni parada segura con el motor real.
- **Tiempo de viaje:** OSRM con perfil de automóvil; no está validado para camiones.
- **Terminales:** solo COFCO PGSM.
- **Robos:** son 3 hechos publicados, ubicados en el centro de cada localidad, no en el lugar del hecho.
- **Convoy:** simulado.
- **Reportes y avisos:** quedan en memoria y se pierden al reiniciar. Los reportes no van a la API del rol A y no se reenvían a otros choferes.
- **Datos de ejemplo:** sin `MOTOR_REAL=1`, el bot usa datos inventados de prueba (incluidos riesgo, rutas y parada) y los rotula "DATOS DE EJEMPLO".
- No usa modelos de IA.

## Preparar (una sola vez, Windows, desde `rol_c/`)

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

En `.env` poner el token de un bot propio (se crea con @BotFather) y, para usar el cálculo real, `MOTOR_REAL=1` y `MOTOR_URL=http://127.0.0.1:8001`. No subir `.env`.

## Prender (una terminal cada uno)

Primero el cálculo del rol B, en el puerto 8001 (necesita Internet para OSRM). Después:

```
.\.venv\Scripts\python.exe -m uvicorn mapa.app:app --port 8000
.\.venv\Scripts\python.exe -m bot.main
```

Mapa: http://127.0.0.1:8000

## Probar

```
$env:PYTHONUTF8=1
.\.venv\Scripts\python.exe -m tests.test_flujo
```

La prueba simula Telegram y usa datos de ejemplo.

Guion de demo: [docs/guion-demo.md](docs/guion-demo.md) · Slides: [docs/slides.md](docs/slides.md) · Respuestas al jurado: [docs/respuestas-jurado.md](docs/respuestas-jurado.md) · Grabación: [docs/guion-grabacion.md](docs/guion-grabacion.md)
