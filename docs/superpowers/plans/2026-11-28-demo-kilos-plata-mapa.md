# Demo de logística: kilos, plata y evidencia Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mejorar el mapa y el bot de Copiloto Cosecha para mostrar impacto y evidencia, recomendar espera/convoy, ejecutar dos demos rápidas, tolerar fallas externas y registrar diferencias de balanza.

**Architecture:** Mantener FastAPI/SQLite y semillas existentes. Separar evidencia/KPIs del mapa, escenarios demo con caché local, y cálculo/persistencia de pesaje; integrar mediante endpoints y callbacks Telegram. Diferenciar datos publicados, reportes sin verificar y simulaciones.

**Tech Stack:** Python, FastAPI, httpx, SQLite, python-telegram-bot, HTML/JavaScript, Leaflet, pytest.

**Spec:** `docs/superpowers/specs/2026-11-28-demo-kilos-plata-mapa-design.md`

## Global Constraints

- Mostrar “Sin datos” cuando no haya valor sustentable.
- No prometer seguridad ni cupo.
- Rotular A/B como ejemplos.
- Las consultas externas tienen timeout de 3 segundos.
- Pesajes nuevos son reportes comunitarios pendientes, no incidentes confirmados.
- No mostrar pesos argentinos sin precio por kg y fecha/fuente verificables.
- No atribuir faltantes a corredores sin ubicación/tramo asociado.

## Review Focus

- CSV/fuente/coordenadas ausentes: devolver SIN DATOS, no inventar ubicaciones (Task 1).
- Hora/ventana nula: no calcular esperas inválidas (Task 2).
- Timeout, error HTTP o JSON inválido: fallback local rotulado en hasta 3 s (Task 3).
- Entrada de balanza inválida, negativa, cero o sobrepeso: validar sin falso faltante (Task 4).
- Reportes existentes sin peso: no sumarlos a toneladas protegidas (Task 1).

---

### Task 1: Evidencia, KPIs y panel de impacto

**Files:** Create `rol_c/mapa/evidencia.py`; modify `rol_c/mapa/app.py` and `rol_c/mapa/static/index.html`; test `rol_c/tests/test_mapa_integracion.py`.

**Interfaces:** `cargar_incidentes() -> list[dict]`, `resumen_kpis(reportes, incidentes) -> dict`; `GET /api/evidencia` y `GET /api/kpis`.

- [ ] Probar casos CSV documentados, precisión/fuente, CSV vacío y KPI sin carga.
- [ ] Ejecutar `python -m pytest rol_c/tests/test_mapa_integracion.py -q` y comprobar fallo inicial.
- [ ] Implementar lectura segura CSV y endpoints con coordenadas de referencia/precisión explícitas.
- [ ] Añadir KPIs, panel STOP/carga y marcadores clicables; no calcular dinero sin precio documentado.
- [ ] Repetir la prueba focalizada y confirmar PASS.

### Task 2: Parada temprana y convoy

**Files:** Create `rol_c/seed/paradas_candidatas.json`, `rol_c/bot/paradas.py`; modify `rol_c/bot/callbacks.py`, `rol_c/bot/textos.py`; test `rol_c/tests/test_flujo.py`.

**Interfaces:** `seleccionar_parada(plan: dict, terminal: str) -> dict | None`; candidatos con estado `por_verificar`.

- [ ] Probar MUY_TEMPRANO con candidato, ventana nula y terminal sin candidato; no prometer seguridad.
- [ ] Ejecutar prueba focalizada y comprobar fallo inicial.
- [ ] Implementar catálogo local y distancia/espera calculadas desde los horarios disponibles.
- [ ] Enviar ubicación y hora objetivo en MUY_TEMPRANO; mantener convoy como simulado.
- [ ] Repetir prueba focalizada y confirmar PASS.

### Task 3: Casos A/B y fallback local

**Files:** Modify `rol_c/bot/main.py`, `rol_c/bot/callbacks.py`, `rol_c/bot/clientes.py`, `rol_c/mapa/app.py`; reuse route fixtures in `rol_c/seed/motor_*.json`; test `rol_c/tests/test_demo.py` y `rol_c/tests/test_mapa_integracion.py`.

**Interfaces:** `cargar_caso_demo(caso: str) -> dict`; `consultar_dato_con_fallback(url, fixture, timeout=3.0) -> tuple[dict, str]` con procedencia live/cache/demo; callbacks A/B llaman flujo de plan existente y actualizan mapa.

- [x] Probar casos A/B locales, procedencia demo y fallback de antecedentes sin backend.
- [x] Implementar botones y callbacks con horarios sobre fixtures locales; evitan OSRM y marcan clima SIN DATOS porque no hay integración Open-Meteo.
- [x] Limitar a 3 s la consulta de antecedentes; usar última respuesta válida o fixture local si falla.
- [x] Ejecutar pruebas focalizadas y confirmar PASS.

### Task 4: Chequeo de balanza

**Files:** Modify `reportes.py`, `rol_c/bot/clientes.py`, `rol_c/bot/main.py`, `rol_c/mapa/app.py`, `rol_c/mapa/static/index.html`; create `rol_c/bot/balanza.py`; test `rol_c/tests/test_balanza.py`.

**Interfaces:** `calcular_faltante(kg_carta: int, kg_balanza: int, umbral: float = 0.02) -> dict`; `POST /reportes/balanza`; comando Telegram `/balanza`.

- [ ] Probar 49300/43940 (5360 kg, 10,87%), igualdad, sobrepeso, ceros, negativos, formato inválido e idempotencia.
- [ ] Ejecutar pruebas de persistencia/flujo y comprobar fallo inicial.
- [ ] Implementar cálculo y persistencia idempotente mediante migración SQLite aditiva.
- [ ] Registrar comando, validar entrada y mostrar reporte pendiente en mapa sin mezclar evidencia publicada.
- [ ] Repetir pruebas focalizadas y confirmar PASS.

### Task 5: Guion y verificación integrada

**Files:** Modify `rol_c/README.md`, `rol_c/docs/guion-demo.md`.

- [x] Actualizar el orden del guion: impacto/evidencia, caso A/B, parada/convoy y balanza.
- [x] Documentar ausencia de precio verificable, paradas por verificar, dependencia de teselas y convoy simulado.
- [x] Ejecutar pruebas focalizadas y flujo del bot; revisar fallback local con backend remoto inaccesible.
- [x] Ejecutar `git diff --check` y revisar el alcance sin modificar los cambios previos ajenos.
