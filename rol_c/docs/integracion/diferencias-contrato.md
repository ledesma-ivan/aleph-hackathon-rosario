# Integración: contrato (sección 3) contra el código en `main`

Comparado: `main` en `a531dd2` (28/11, 14:02, incluye el PR #4) contra la sección 3 de `ROL_C_Copiloto_bajada_a_puerto.md` y contra el cliente local de `rol_c/`. Se comparó leyendo el código, sin ejecutarlo.

## Lo que hay que resolver

1. **Reportes: el bot y la API no son compatibles** (rol A y rol C). Ningún reporte del bot puede entrar a la API tal como están.
2. **COFCO PGSM tiene dos coordenadas distintas** (rol B y rol C), a unos 3 km. El mapa dibuja el anillo de 30 km con un centro y el motor calcula el cruce con otro.
3. **El motor no entrega riesgo ni parada segura** (rol A y rol B). Hoy el bot muestra SIN DATOS.

## Motor: entrada (3.1)

| Tema | Sección 3 | `main` | Cliente de `rol_c` |
|---|---|---|---|
| Endpoint | `POST /evaluar_ruta` (a confirmar) | `POST /salida` | usa `/salida` ✅ |
| `origen` | `{"lat", "lon"}` o nombre | `[lat, lon]` o nombre; el objeto no se acepta | manda `[lat, lon]` ✅ |
| `terminal` | 3 códigos | solo `COFCO_PGSM` | ofrece solo esa ✅ |
| `margen_demora_min` | 30 en el ejemplo | obligatorio, ≥ 0 | manda 30 ✅ |
| `tiempo_viaje_min_opcional` | `null` | `null` o entero > 0; si viene, reemplaza a OSRM | manda `null` ✅ |

Los demás campos (`turno_inicio`, `turno_fin`, `hora_salida_probada`) coinciden. `main` exige zona horaria en las fechas. Errores: 422 por entrada inválida y 502 si falla OSRM.

## Motor: salida (3.2)

| Campo | Sección 3 | `main` |
|---|---|---|
| `tiempo_viaje_min`, `hora_sugerida_salida`, `rango_llegada.desde/hasta` | presentes | coinciden |
| `hora_cruce_anillo_30km` | siempre una hora | puede ser `null` |
| `estado_stop` | 3 valores | mismos 3 valores o `null` (sin cruce) |
| `riesgo_boquilleo` | `BAJO`/`MEDIO`/`ALTO` | siempre `null` |
| `parada_segura` | objeto | siempre `null` |
| `riesgo_score` | 0 a 100 | no existe |
| `rutas.directa` / `rutas.segura` | dos rutas | no existe |
| `tramos_riesgo` | lista | no existe |
| `puntos_riesgo_ruta` | no figura | nuevo, siempre `null` |
| `ruta_geojson` | `FeatureCollection` dentro de cada ruta | un solo `Feature` en la raíz |
| `properties` de la ruta | `nivel` por tramo | `fuente`, `perfil`, `distancia_km`, `duracion_min`; sin `nivel` |
| `motivo_alerta` | texto para el chofer | varios textos unidos con ` \| `, con códigos (`SIN_EVALUAR`) y fechas ISO |

Reglas de `estado_stop`:

- `TARDE_FUERA_TURNO`: la sección 3 dice "llega después de `turno_fin`". `main` suma la demora máxima (`llegada + margen_demora_min > turno_fin`), así que marca tarde en más casos.
- `estado_stop` queda en `null` solo cuando falta el cruce del anillo. El cliente vuelve a consultar con la hora sugerida cuando recibe `null` en la primera consulta.
- Desde el PR #4, la duración se redondea al segundo.

El cliente ya limpia `motivo_alerta` y deja `rutas` vacío (`bot/clientes.py`).

## API de reportes (3.3)

| Tema | Sección 3 y cliente | `main` (`reportes.py`) |
|---|---|---|
| Cuerpo del `POST /reportes` | `lat`, `lon`, `tipo`, `origen`, `user`, `ts` | `evento_id` (UUID), `corredor` (1 a 80 caracteres), `tipo` |
| `tipo` | `boquilleo`, `piedras`, `seguimiento`, `otro` | `ataque`, `zona_oscura` |
| Autenticación | ninguna | `Authorization: Bearer <BOT_TOKEN_INTERNO>` |
| Respuesta | `{"id": ...}` | `{"evento_id", "estado": "RECIBIDO"}` |
| `GET /reportes?desde=<id>` | lista con `lat`, `lon` | no existe |

Consecuencias:

- Con `MODO_DEMO=0`, la API rechaza el envío, el cliente lo manda al mapa local y el chofer ve "Reporte enviado" aunque la API no lo tenga.
- La API no guarda `lat`/`lon`, así que el mapa no podría ubicar sus reportes aunque existiera el `GET`.
- `/reportes` y `/salida` están en la misma app. El cliente usa por defecto `API_URL` en el puerto 8002 y `MOTOR_URL` en el 8001: `API_URL` debería apuntar al mismo servidor que `MOTOR_URL`.

Opciones: (a) el rol A acepta `lat`, `lon` y los 4 tipos y agrega el `GET`; (b) el rol C se adapta a `evento_id`/`corredor`, y el mapa sigue con sus reportes en memoria. Para la demo, (b) o dejarlo como está es lo de menor riesgo.

## Catálogo de terminales (3.4)

| | Sección 3 y `seed/terminales.json` | `main` (`rol_b/ruta.py`) |
|---|---|---|
| Dónde vive | archivo compartido | diccionario dentro del código |
| `COFCO_PGSM` | -32.72, -60.73 | -32.694889, -60.723444 (muelle) |
| `UNIDAD_6`, `RENOVA_TIMBUES` | incluidas | no están |

Propuesta: el rol C copia las coordenadas del muelle a `seed/terminales.json`.

## Endpoints de `main` que la sección 3 no menciona

| Endpoint | Entrega | Uso posible en `rol_c` |
|---|---|---|
| `POST /ruta/antecedentes` | recibe `[{"localidad", "corredor"}]`; devuelve `tramos_criticos` y `antecedentes_locales` | mostrar antecedentes de la ruta; hay que saber qué localidades cruza |
| `GET /ruta/rafaela-cofco-pgsm` | `geometria`, `duration`, `distancia_km`, `vias`, `antecedentes`, `acceso_camiones` | solo Rafaela → COFCO |

El cruce geográfico (`cruce_geografico`) solo se usa en la ruta fija de Rafaela. Pedido para el rol A: exponerlo para cualquier geometría, y así completar el riesgo de las otras localidades.
