# Copiloto Cosecha (Complemento a STOP 5.0)

**Track Logística · Aleph Hackathon Rosario**

Asistente en Telegram conectado a un mapa web en tiempo real para transportistas que llevan granos al Gran Rosario.

## ¿Qué resuelve?

Aunque STOP 5.0 asigna turno horario y controla el ingreso en un radio de 30 km, prohibiendo entrar más de dos horas antes, el chofer todavía tiene que decidir cuándo salir desde su localidad según el clima y el tránsito. También necesita saber si en su recorrido hubo robos de carga (boquilleo), un problema que genera pérdidas de cereal y demoras.

## Qué hace hoy

- **Cálculo de salida y margen STOP 5.0.** El chofer elige origen, terminal y turno STOP en Telegram. Con la ruta de OSRM, el copiloto calcula cuándo salir, el cruce del anillo de 30 km y la llegada, y avisa si cruzaría el anillo demasiado temprano o llegaría tarde.
- **Antecedentes de boquilleo.** Muestra los robos publicados en prensa (2023-2026) por los que pasa la ruta, con fecha y fuente.
- **Alertas colaborativas.** El chofer reporta un ataque desde Telegram en dos toques y el aviso aparece en el mapa en vivo, guardado en SQLite y marcado como sin verificar.

## Próximos pasos (todavía no implementados)

- Clima, luz solar y tránsito (Open-Meteo) en el cálculo de salida.
- Riesgo de boquilleo por tramo y hora: hoy hay 3 hechos publicados, insuficientes para estimarlo.
- Puntos de espera seguros verificados y tiempos reales de camión.
- Más terminales además de COFCO PGSM.

## Probar el backend

Desde la raíz del repositorio, con Python y uv instalados, ejecutá lo siguiente en PowerShell.

```powershell
$env:BOT_TOKEN_INTERNO = [guid]::NewGuid().ToString()
uv run --with-requirements requirements.txt uvicorn reportes:app --port 8001
```

El backend unificado se inicia en el puerto `8001`; abrí la [documentación interactiva](http://127.0.0.1:8001/docs) para probar las consultas.

| Endpoint | Uso |
| --- | --- |
| `POST /salida` | Calcula la hora de salida, el cruce del anillo de 30 km, el rango de llegada y el estado STOP. Ver [Cálculo de salida](#cálculo-de-salida-post-salida). Requiere conexión a Internet si el tiempo sale de OSRM. |
| `GET /ruta/rafaela-cofco-pgsm` | Devuelve `geometria` (GeoJSON) y `duration` (segundos) del mismo recorrido de automóvil de OSRM entre Rafaela y el muelle COFCO PGSM. Requiere conexión a Internet. |
| `POST /ruta/antecedentes` | Recibe una lista de objetos con `localidad` y `corredor` y consulta los antecedentes por nombre. |
| `POST /reportes` | Recibe `evento_id` (UUID), `lat`, `lon`, `tipo` (`boquilleo`, `piedras`, `seguimiento`, `otro`, `ataque` o `zona_oscura`) y `origen`. Requiere `Authorization: Bearer <BOT_TOKEN_INTERNO>`. |
| `POST /reportes/balanza` | Registra `evento_id`, `kg_carta`, `kg_balanza` y ubicación opcional como control pendiente. Requiere el mismo token. |
| `GET /reportes/pendientes` | Devuelve hasta 50 reportes pendientes con ubicación y estado. Requiere el mismo token interno. |

Los avisos se guardan en SQLite, por defecto en `reportes.sqlite3` junto al backend. La variable `REPORTES_DB` permite elegir otro archivo. Los reportes de Telegram usan un UUID estable para que los reintentos no dupliquen filas. La [base de incidentes publicados](data/incidentes.csv) conserva la fecha del hecho, la fuente y la precisión geográfica disponible.

## Cálculo de salida (`POST /salida`)

Código en [`rol_b/`](rol_b/). Pruebas: `python -m unittest discover -s tests`. Ejemplo de entrada: [`ejemplos/entrada_ejemplo.json`](ejemplos/entrada_ejemplo.json).

**Entrada.** `origen` (`[lat, lon]` o `"Rafaela"`), `terminal` (`COFCO_PGSM`), `turno_inicio` y `turno_fin` en ISO 8601 con zona horaria (`2026-11-29T06:00:00-03:00`), `margen_demora_min`, `hora_salida_probada` (opcional) y `tiempo_viaje_min_opcional` (opcional: si viene, reemplaza el tiempo de OSRM y sirve de respaldo si OSRM falla).

**Cómo calcula.**

- **Tiempo de viaje:** ruta de OSRM desde el origen hasta el muelle COFCO PGSM, con perfil de automóvil. Un camión puede tardar más. Todavía no usa clima ni tránsito.
- **Hora sugerida:** `turno_inicio` menos el tiempo de viaje, para llegar cuando abre la franja.
- **Rango de llegada:** de la llegada a la llegada más `margen_demora_min`.
- **Cruce del anillo de 30 km:** centro en el muelle COFCO PGSM. Se busca el punto donde la ruta entra por primera vez al círculo y la hora se estima según la proporción del recorrido hecha hasta ahí, suponiendo velocidad pareja.
- **Estado STOP:** `MUY_TEMPRANO_MULTA` si cruza el anillo más de 2 h antes de `turno_inicio`; `TARDE_FUERA_TURNO` si llega después de `turno_fin` contando la demora máxima; `EN_VENTANA` en cualquier otro caso. Sin ruta no hay cruce: `estado_stop` queda en `null` y `motivo_alerta` empieza con `SIN_EVALUAR`.

El rango de llegada, el cruce y el estado se calculan para `hora_salida_probada` si viene, o para la hora sugerida si no. `motivo_alerta` es `null` cuando no hay nada que avisar. Errores: 422 por entrada inválida (por ejemplo, fecha sin zona horaria o terminal fuera del catálogo) y 502 si OSRM no responde y no hay tiempo manual.

En la prueba Rafaela → COFCO PGSM con turno de 20 a 22: 161 min de viaje, salida sugerida 17:19, cruce del anillo 19:33 y llegada 20:00–20:30, en ventana. El bot de Telegram mostró los mismos horarios.

## Alcance de la demo

La ruta devuelve un bloque `antecedentes` con la evidencia periodística y cartográfica. Se cruza la línea de OSRM con el interior de los límites administrativos disponibles para Pueblo Andino, San Lorenzo y Rosario. Para incluir un hecho de corredor se exige además que el tramo de OSRM coincida por nombre dentro del municipio. Un tramo sin coincidencias en la consulta por ruta puede reflejar cobertura incompleta o diferencias de nombres. `SIN_DATOS` indica que la consulta completa quedó sin antecedentes coincidentes. [Polígonos del IGN y consulta de origen](data/limites.geojson)

En la prueba Rafaela → COFCO PGSM, el recorrido de 223,9 km atravesó la comuna de Pueblo Andino y devolvió su antecedente local. Los registros de San Lorenzo y Circunvalación quedaron fuera.

La referencia de destino es el muelle. El municipio publicó el acceso camionero por Bulevar América y Vucetich hasta la playa. Falta confirmar el portón y validar el itinerario pesado. [Ficha de la terminal](https://www.argentina.gob.ar/economia/agencia-nacional-de-puertos-y-navegacion/puertos/cofco-argentina-sa-pgsm) · [Circuito publicado](https://www.mpgsm.gob.ar/de-grandis-abordo-la-logistica-de-ingreso-y-egreso-de-camiones-en-puerto-de-cara-a-la-cosecha-gruesa/)

Abrí el mapa del bot en [http://127.0.0.1:8000](http://127.0.0.1:8000) con su servidor en marcha. El panel muestra el antecedente de Pueblo Andino para Rafaela → COFCO con fecha, fuente y el área de referencia. El campo `riesgo_boquilleo` indica cobertura documental (`CON_ANTECEDENTES` o `SIN_DATOS`). Los polígonos representan localidades.

El panel de avisos consulta los reportes autenticados cada tres segundos. Los reportes se guardan en SQLite y aparecen como pendientes de verificación; el mapa los vuelve a cargar después de reiniciar.
