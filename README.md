# Copiloto de Bajada a Puerto

**Track Logística · Aleph Hackathon Rosario.** El proyecto busca complementar el turno STOP con información para planificar la salida del camión y consultar antecedentes documentados durante el viaje al puerto.

## Probar el backend

Desde la raíz del repositorio, con Python y uv instalados, ejecutá lo siguiente en PowerShell.

```powershell
$env:BOT_TOKEN_INTERNO = [guid]::NewGuid().ToString()
uv run --with-requirements requirements.txt uvicorn reportes:app
```

Abrí la [documentación interactiva](http://127.0.0.1:8000/docs) para probar las consultas.

| Endpoint | Uso |
| --- | --- |
| `GET /ruta/rafaela-cofco-pgsm` | Obtiene de OSRM la geometría de automóvil entre el centro de Rafaela y el muelle COFCO PGSM. Requiere conexión a Internet. |
| `POST /ruta/antecedentes` | Recibe una lista de objetos con `localidad` y `corredor` y consulta los antecedentes por nombre. |
| `POST /reportes` | Recibe `evento_id` (UUID), `corredor` y `tipo` (`ataque` o `zona_oscura`). El bot debe enviar `Authorization: Bearer <BOT_TOKEN_INTERNO>` y conservar el UUID al reintentar. |

Los avisos se guardan en SQLite, por defecto en `reportes.sqlite3`. La variable `REPORTES_DB` permite elegir otro archivo. La [base de incidentes publicados](data/incidentes.csv) conserva la fecha del hecho, la fuente y la precisión geográfica disponible.

## Alcance de la demo

La ruta devuelve un bloque `antecedentes` con la evidencia periodística y cartográfica. Se cruza la línea de OSRM con el interior de los límites administrativos disponibles para Pueblo Andino, San Lorenzo y Rosario. Para incluir un hecho de corredor se exige además que el tramo de OSRM coincida por nombre dentro del municipio. Un tramo sin coincidencias en la consulta por ruta puede reflejar cobertura incompleta o diferencias de nombres. `SIN_DATOS` indica que la consulta completa quedó sin antecedentes coincidentes. [Polígonos del IGN y consulta de origen](data/limites.geojson)

En la prueba Rafaela → COFCO PGSM, el recorrido de 223,9 km atravesó la comuna de Pueblo Andino y devolvió su antecedente local. Los registros de San Lorenzo y Circunvalación quedaron fuera.

La referencia de destino es el muelle. El municipio publicó el acceso camionero por Bulevar América y Vucetich hasta la playa. Falta confirmar el portón y validar el itinerario pesado. [Ficha de la terminal](https://www.argentina.gob.ar/economia/agencia-nacional-de-puertos-y-navegacion/puertos/cofco-argentina-sa-pgsm) · [Circuito publicado](https://www.mpgsm.gob.ar/de-grandis-abordo-la-logistica-de-ingreso-y-egreso-de-camiones-en-puerto-de-cara-a-la-cosecha-gruesa/)

El mapa Leaflet, el cliente Telegram, el cálculo de ventana STOP y la integración meteorológica con Open-Meteo forman parte de la demo prevista.
