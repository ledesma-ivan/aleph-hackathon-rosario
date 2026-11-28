# Estado en GitHub · 28/11, verificado 15:40

`main` = `89869ec` (último merge: #7, 15:23). Local de `rol_c` = `27699da`, con `mapa/static/index.html` modificado sin commitear.

## 1. PRs por rol

El rol de cada persona se dedujo de lo que subió: A = ledesma-ivan, B = PepiGercek, C = ivangonzalezseguezzo.

| Rol | PR | Autor | Qué cambia | Estado (hora) |
|---|---|---|---|---|
| A datos y riesgo | sin PR | ledesma-ivan | API de reportes, antecedentes y README (4 commits directos) | en `main` (11:56 a 12:29) |
| A (toca también B y C) | #6 | ledesma-ivan | Antecedentes en el motor y el mapa, reportes en la API, balanza, paradas | **abierto**, `f38c6fb` (15:31) |
| B ruteo y salida | #1 | PepiGercek | `POST /salida` y hora de salida | fusionado (12:26) |
| B | #2 | PepiGercek | OSRM, GeoJSON, cruce del anillo y estado STOP | fusionado (12:58) |
| B | #4 | PepiGercek | Redondeo de la duración al segundo | fusionado (14:02) |
| B | #7 | PepiGercek | COFCO del mapa en el muelle | fusionado (15:23) |
| B | #8 | PepiGercek | Documentación de `POST /salida`, comentarios y ejemplo | **abierto**, `740f093` (15:18) |
| C bot y mapa | #3 | ivangonzalezseguezzo | Bot y mapa; incluye `fb05ade` de ledesma-ivan (consulta sincronizada) | fusionado (14:07) |
| C | #5 | ivangonzalezseguezzo | Localidades, aviso de salida, antecedentes en el mapa | **abierto**, `449ad3a`; PepiGercek comentó ✅ (14:47) |

## 2. Qué falta respecto del contrato (sección 3)

| Rol | Tema | En `main` | Con #6 (sin fusionar) |
|---|---|---|---|
| A | `riesgo_boquilleo` | `null` | estado de antecedentes o `SIN_DATOS`, no `BAJO`/`MEDIO`/`ALTO` |
| A | `riesgo_score` y `tramos_riesgo` | no existen | siguen sin existir |
| A | `POST /reportes` | pide `evento_id`, `corredor`, 2 tipos y token | acepta `lat`/`lon` y los 4 tipos; sigue pidiendo `evento_id` y token |
| A | `GET /reportes?desde=` | no existe | no existe; agrega `GET /reportes/pendientes` con token |
| B | `parada_segura` | `null` | el motor sigue en `null`; el bot elige una de una lista propia |
| B | Rutas `directa` y `segura`, `properties.nivel` | no existen | no existen |
| B | Terminales `UNIDAD_6` y `RENOVA_TIMBUES` | no calculadas | sin cambio verificado |
| C | Reportes contra la API | el bot manda el formato de la sección 3 y la API no lo acepta | trae cambios en el bot que chocan con #5 y con local |
| C | Catálogo de terminales | COFCO ya alineada (#7) | sin cambio |

`diferencias-contrato.md` quedó desactualizado en un punto: las coordenadas de COFCO ya se corrigieron.

## 3. Rol C: local contra `rol-c/ajustes-demo` (#5)

Commits locales cuyo contenido **no** está en GitHub (salvo COFCO, que ya entró por #7):

| Commit | Hora | Archivos |
|---|---|---|
| `246e79f` | 14:38 | `docs/spec-mapa.md` |
| `fd61ebd` | 14:45 | `bot/clientes.py`, `mapa/app.py`, `mapa/static/index.html` |
| `64ecc48` | 14:48 | `mapa/static/index.html` |
| `d428706` | 14:52 | `bot/catalogo.py`, `bot/conversacion.py`, `bot/textos.py`, `tests/test_flujo.py` |
| `87bfdd6` | 14:57 | `docs/maqueta-mapa-futurista.html` |
| `8eebc2e` | 15:03 | `docs/guion-demo.md`, `docs/respuestas-jurado.md`, `docs/slides.md` |
| `22f7943` | 15:15 | `README.md`, `bot/textos.py`, `docs/guion-grabacion.md`, `mapa/static/index.html` |
| `d1c4ec0` | 15:19 | `seed/terminales.json` |
| `27699da` | 15:36 | `mapa/static/index.html` |

Además, sin commitear: `mapa/static/index.html`. Y este archivo, nuevo.

| Combinación simulada | ¿Choca? |
|---|---|
| Local `27699da` con `main` | No |
| Local con #8 | No |
| Local con #6 | **Sí, 11 archivos:** `README.md`, `bot/callbacks.py`, `bot/clientes.py`, `bot/conversacion.py`, `bot/main.py`, `bot/reportes.py`, `bot/textos.py`, `docs/guion-demo.md`, `mapa/app.py`, `mapa/static/index.html`, `tests/test_flujo.py` |

## 4. Fusiones pendientes antes de las 17:30

| Orden | Qué | Riesgo | Por qué |
|---|---|---|---|
| 0 | Subir los commits locales a `rol-c/ajustes-demo` (push sin forzar) | medio | actualiza #5 con código que esta sesión no probó y que nadie revisó en GitHub |
| 1 | #8 | bajo | documentación y comentarios; sin choques |
| 2 | #5 | medio con los commits nuevos | sin choques con `main`; conviene probar bot, motor y mapa juntos antes |
| 3 | #6, solo si el equipo lo decide | **alto** | 11 archivos en conflicto después de #5, cambia el motor y la API, llegó después del corte de las 15:00 |

Sugerencia: fijar las 16:15 como límite para decidir el #6. Si no está combinado y probado, queda fuera de la entrega.

Si entra el #6: cada `.env` necesita `BOT_TOKEN_INTERNO` y `API_URL` en el puerto 8001, hay que instalar sus dependencias nuevas, actualizar `repo_equipo` y reiniciar motor, mapa y bot.

## Sin confirmar

- No se ejecutó código: no se verificaron las pruebas de #6, #8 ni de los commits locales.
- Los choques se simularon con `git merge-tree`; el estado "mergeable" de GitHub no se pudo consultar ahora.
- No se revisaron checks de CI ni aprobaciones formales.
- La conexión con GitHub falló por momentos; las ramas y los PRs listados se confirmaron por la API a las 15:39.
