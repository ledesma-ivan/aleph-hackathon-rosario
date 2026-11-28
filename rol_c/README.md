# Rol C: bot de Telegram y mapa en vivo

## Preparar (una sola vez, Windows, desde `rol_c/`)

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

En `.env` poner el token de un bot propio (se crea con @BotFather). No subir `.env`.

## Prender

Iniciá el backend unificado desde la raíz del repositorio en una terminal. Usá el mismo token en el backend y en `rol_c/.env`:

```powershell
$env:BOT_TOKEN_INTERNO = "token-local-compartido"
uv run --with-requirements requirements.txt uvicorn reportes:app --port 8001
```

En `rol_c/.env`, configurá `BOT_TOKEN_INTERNO` con ese mismo valor y `API_URL=http://127.0.0.1:8001`.
Los reportes se guardan en `reportes.sqlite3` junto al backend; `REPORTES_DB` permite elegir otra ruta.

En dos terminales desde `rol_c/`, iniciá el mapa y el bot:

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
.\.venv\Scripts\python.exe -m tests.test_flujo
```

## Qué es simulado o de ejemplo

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
