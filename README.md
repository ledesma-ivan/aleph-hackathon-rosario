# Copiloto de Bajada a Puerto (Complemento a STOP 5.0)

**Track Logística · Aleph Hackathon Rosario**

Asistente en Telegram conectado a un mapa web en tiempo real para transportistas que llevan granos al Gran Rosario.

## ¿Qué resuelve?

Aunque STOP 5.0 asigna turno horario y controla el ingreso en un radio de 30 km, prohibiendo entrar más de dos horas antes, el chofer todavía tiene que decidir cuándo salir desde su localidad según el clima y el tránsito. También necesita saber si en su recorrido hubo robos de carga (boquilleo), un problema que genera pérdidas de cereal y demoras.

## Cómo funciona el copiloto previsto

- **Cálculo de salida y margen STOP 5.0.** El chofer ingresa origen, terminal y turno STOP. Con la ruta de OSRM y los datos de clima y luz solar de Open-Meteo, el copiloto estima cuándo conviene salir y avisa si cruzaría el anillo demasiado temprano o llegaría tarde a la terminal.
- **Mapa de riesgo de boquilleo.** Combina antecedentes publicados en prensa entre 2023 y 2026 con las condiciones de luz y clima previstas para el viaje. Si el chofer viene adelantado, sugiere puntos de espera seguros.
- **Alertas colaborativas en un toque.** Si un chofer detecta un corte, una zona oscura o un ataque, puede reportarlo desde Telegram para que los camiones que vienen atrás vean el aviso en el mapa.

## Probar el backend

Desde la raíz del repositorio, con Python y uv instalados, ejecutá lo siguiente en PowerShell.

```powershell
$env:BOT_TOKEN_INTERNO = [guid]::NewGuid().ToString()
uv run --with-requirements requirements.txt uvicorn reportes:app --port 8001
```

El backend unificado se inicia en el puerto `8001`; abrí la [documentación interactiva](http://127.0.0.1:8001/docs) para probar las consultas.

| Endpoint | Uso |
| --- | --- |
| `GET /ruta/rafaela-cofco-pgsm` | Devuelve `geometria` (GeoJSON) y `duration` (segundos) del mismo recorrido de automóvil de OSRM entre Rafaela y el muelle COFCO PGSM. Requiere conexión a Internet. |
| `POST /ruta/antecedentes` | Recibe una lista de objetos con `localidad` y `corredor` y consulta los antecedentes por nombre. |
| `POST /reportes` | Recibe `evento_id` (UUID), `lat`, `lon`, `tipo` (`boquilleo`, `piedras`, `seguimiento`, `otro`, `ataque` o `zona_oscura`) y `origen`. Requiere `Authorization: Bearer <BOT_TOKEN_INTERNO>`. |
| `POST /reportes/balanza` | Registra `evento_id`, `kg_carta`, `kg_balanza` y ubicación opcional como control pendiente. Requiere el mismo token. |
| `GET /reportes/pendientes` | Devuelve hasta 50 reportes pendientes con ubicación y estado. Requiere el mismo token interno. |

Los avisos se guardan en SQLite, por defecto en `reportes.sqlite3` junto al backend. La variable `REPORTES_DB` permite elegir otro archivo. Los reportes de Telegram usan un UUID estable para que los reintentos no dupliquen filas. La [base de incidentes publicados](data/incidentes.csv) conserva la fecha del hecho, la fuente y la precisión geográfica disponible.

## Alcance de la demo

La ruta devuelve un bloque `antecedentes` con la evidencia periodística y cartográfica. Se cruza la línea de OSRM con el interior de los límites administrativos disponibles para Pueblo Andino, San Lorenzo y Rosario. Para incluir un hecho de corredor se exige además que el tramo de OSRM coincida por nombre dentro del municipio. Un tramo sin coincidencias en la consulta por ruta puede reflejar cobertura incompleta o diferencias de nombres. `SIN_DATOS` indica que la consulta completa quedó sin antecedentes coincidentes. [Polígonos del IGN y consulta de origen](data/limites.geojson)

En la prueba Rafaela → COFCO PGSM, el recorrido de 223,9 km atravesó la comuna de Pueblo Andino y devolvió su antecedente local. Los registros de San Lorenzo y Circunvalación quedaron fuera.

La referencia de destino es el muelle. El municipio publicó el acceso camionero por Bulevar América y Vucetich hasta la playa. Falta confirmar el portón y validar el itinerario pesado. [Ficha de la terminal](https://www.argentina.gob.ar/economia/agencia-nacional-de-puertos-y-navegacion/puertos/cofco-argentina-sa-pgsm) · [Circuito publicado](https://www.mpgsm.gob.ar/de-grandis-abordo-la-logistica-de-ingreso-y-egreso-de-camiones-en-puerto-de-cara-a-la-cosecha-gruesa/)

Abrí el mapa del bot en [http://127.0.0.1:8000](http://127.0.0.1:8000) con su servidor en marcha. El panel muestra el antecedente de Pueblo Andino para Rafaela → COFCO con fecha, fuente y el área de referencia. El campo `riesgo_boquilleo` indica cobertura documental (`CON_ANTECEDENTES` o `SIN_DATOS`). Los polígonos representan localidades.

El panel de avisos consulta los reportes autenticados cada tres segundos. Los reportes se guardan en SQLite y aparecen como pendientes de verificación; el mapa los vuelve a cargar después de reiniciar.
