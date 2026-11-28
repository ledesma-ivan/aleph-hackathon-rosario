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
- **Reportes:** los nuevos se envían al backend autenticado y se guardan pendientes en SQLite; los reportes semilla son ejemplos. No se reenvían a otros choferes.
- **Avisos de salida:** quedan en memoria y se pierden al reiniciar el bot.
- **Datos de ejemplo:** sin `MOTOR_REAL=1`, el bot usa datos inventados de prueba (incluidos riesgo, rutas y parada) y los rotula "DATOS DE EJEMPLO".
- No usa modelos de IA.

## Preparar (una sola vez, Windows, desde `rol_c/`)

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

En `.env` poner el token de un bot propio (se crea con @BotFather) y, para usar el cálculo real, `MOTOR_REAL=1` y `MOTOR_URL=http://127.0.0.1:8001`. No subir `.env`.

## Prender

Iniciá el backend unificado desde la raíz del repositorio en una terminal. Usá el mismo token en el backend y en `rol_c/.env`:

```powershell
$env:BOT_TOKEN_INTERNO = "token-local-compartido"
uv run --with-requirements requirements.txt uvicorn reportes:app --port 8001
```

En `rol_c/.env`, configurá `BOT_TOKEN_INTERNO` con ese mismo valor y `API_URL=http://127.0.0.1:8001`.
Los reportes se guardan en `reportes.sqlite3` junto al backend; `REPORTES_DB` permite elegir otra ruta.

En dos terminales desde `rol_c/`, iniciá el mapa y el bot:

Primero el cálculo del rol B, en el puerto 8001 (necesita Internet para OSRM). Después:

```
.\.venv\Scripts\python.exe -m uvicorn mapa.app:app --port 8000
.\.venv\Scripts\python.exe -m bot.main
```

Mapa: http://127.0.0.1:8000

Para usar el cálculo real del rol B, configurar `MOTOR_REAL=1` y `MOTOR_URL=http://127.0.0.1:8001`.
Con `MODO_DEMO=1`, los viajes usan ejemplos, pero los reportes de Telegram igualmente se guardan en SQLite.

## Verificar un reporte persistente

1. En Telegram, iniciá el bot, elegí `📍 Ejemplo Rafaela` y enviá un reporte.
2. Abrí el mapa en http://127.0.0.1:8000 y verificá el marcador y el estado pendiente de verificación.
3. Reiniciá el mapa y el backend. El reporte debe seguir visible desde SQLite.

## Probar

```
$env:PYTHONUTF8=1
.\.venv\Scripts\python.exe -m tests.test_flujo
```

La prueba simula Telegram y usa datos de ejemplo.

Niveles de riesgo, ruta segura y directa, parada segura, convoy y reportes iniciales.
El antecedente de Pueblo Andino se muestra con fecha y fuente en el mapa para la ruta Rafaela → COFCO.
Los reportes iniciales siguen siendo ejemplos; los nuevos llegan al backend y quedan persistidos como pendientes en SQLite.

## Controles de demo de logística

- El mapa muestra alertas recibidas y los incidentes publicados que tienen fuente. La ubicación de los hechos con precisión por localidad/corredor es un punto representativo, no coordenada exacta.
- Camiones activos y toneladas protegidas quedan como “Sin datos” hasta conectar telemetría y confirmaciones de carga. Los 5.360 kg son carga robada documentada, no ahorro confirmado; no se convierten a pesos porque falta una fuente de precio fechada.
- En Telegram, `Caso A · ventana de día` y `Caso B · temprano/noche` cargan horarios y rutas semilla locales sin consultar OSRM. Se identifican como demo; clima figura SIN DATOS porque aún no hay integración de Open-Meteo.
- Parada RN 33 es una candidata aproximada de la semilla, por verificar en existencia, iluminación, acceso y capacidad. No se garantiza seguridad ni cupo. Convoy es simulado.
- Al terminar, enviar `/balanza 49300 43940`. El bot calcula faltante y porcentaje; si el backend está conectado, queda como reporte pendiente, sin atribución automática a un corredor.
- El mapa todavía carga teselas públicas de OpenStreetMap/CARTO; la conectividad puede afectar el fondo cartográfico aunque la ruta y los casos A/B sean locales.
Guion de demo: [docs/guion-demo.md](docs/guion-demo.md) · Slides: [docs/slides.md](docs/slides.md) · Respuestas al jurado: [docs/respuestas-jurado.md](docs/respuestas-jurado.md) · Grabación: [docs/guion-grabacion.md](docs/guion-grabacion.md)
