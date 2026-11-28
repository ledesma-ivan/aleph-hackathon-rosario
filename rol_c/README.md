# Rol C: bot de Telegram y mapa en vivo

## Preparar (una sola vez, Windows, desde `rol_c/`)

```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

En `.env` poner el token de un bot propio (se crea con @BotFather). No subir `.env`.

## Prender (una terminal cada uno)

```
.\.venv\Scripts\python.exe -m uvicorn mapa.app:app --port 8000
.\.venv\Scripts\python.exe -m bot.main
```

Mapa: http://127.0.0.1:8000

Para usar el cálculo del rol B, agregar en `.env` `MOTOR_REAL=1` y `MOTOR_URL=http://127.0.0.1:8001`,
y levantar su API en ese puerto. Requiere los cambios del PR #2.

## Probar

```
.\.venv\Scripts\python.exe -m tests.test_flujo
```

## Qué es simulado o de ejemplo

Niveles de riesgo, ruta segura y directa, parada segura, convoy y reportes iniciales.
Con el motor real, la ruta y los horarios salen del rol B (perfil de automóvil) y el riesgo figura SIN DATOS.
Los reportes quedan en la memoria del mapa y se pierden al reiniciarlo; todavía no van a la API del rol A.
