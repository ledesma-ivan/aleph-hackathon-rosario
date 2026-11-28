# Demo de logística: kilos, plata y evidencia

**Estado:** aprobado por el usuario
**Fecha:** 2026-11-28

## Objetivo

Preparar el mapa y el bot de Telegram de Copiloto Cosecha para una presentación del Track Logística. En pocos segundos, el jurado debe poder relacionar cumplimiento STOP 5.0, carga expuesta, antecedentes documentados y recomendaciones operativas. La demo debe ofrecer dos recorridos con un toque y tolerar demoras o falta de conexión de los servicios de ruta y clima.

## Contexto existente

- `rol_c/mapa/app.py` sirve rutas semilla y antecedentes; `rol_c/mapa/static/index.html` presenta el mapa y reportes.
- `rol_c/bot/main.py` registra callbacks, y `rol_c/bot/callbacks.py` y `conversacion.py` llevan el flujo del viaje.
- `data/incidentes.csv` incluye el caso AND-20260829-01: 5.360 kg en Pueblo Andino, con URL de SL24; y ROS-20231030-01, ataque en Circunvalación/Uriburu con URL de Rosario3.
- Las paradas y convoyes del motor semilla se identifican como simulados. No hay inventario comprobado de estaciones, capacidad real de playa ni disponibilidad de otros camiones.

## Diseño

### 1. Mapa: impacto y evidencia

Agregar una franja de tres indicadores encima del mapa: camiones activos, alertas en vivo y toneladas protegidas. Los datos de actividad derivan de los reportes existentes; el valor de toneladas se calcula únicamente de reportes de carga documentados con faltante en la base. Cuando no haya valor sustentable, mostrar “Sin datos” en vez de inferirlo.

Agregar un panel de impacto STOP/carga. La afirmación STOP se limitará al horario de llegada y regla de dos horas que ya devuelve el motor; expresará “entrada dentro de las 2 hs permitidas” cuando corresponda. El costo monetario no se calculará hasta contar con precio por kg/tonelada y fecha/fuente; mientras falte, presentar los 5.360 kg documentados y evitar “millones de pesos” como cifra verificada.

Los puntos de incidentes mostrarán corredor, localidad, fecha, descripción respaldada por el CSV y enlace a la fuente. La incertidumbre geográfica seguirá visible (por localidad o corredor). Los hechos sin coordenada precisa se asociarán a geometrías de referencia ya disponibles, sin presentarlas como ubicación exacta. Los reportes comunitarios seguirán claramente diferenciados de hechos publicados y verificados.

### 2. Parada segura y convoy

Al obtener `MUY_TEMPRANO_MULTA`, el bot elegirá una parada candidata del catálogo local, calculará su distancia al puerto y estimará cuánto esperar hasta la ventana permitida. La respuesta incluirá nombre, ubicación y hora objetivo; el mapa podrá mostrar el punto. El catálogo incluirá únicamente ubicaciones plausibles como datos de demo con estado explícito “por verificar”, a menos que el repositorio ya contenga evidencia de que el establecimiento es real, iluminado y apto para camiones pesados. No prometer seguridad/cupo.

El botón de convoy informará coincidencias del escenario de demo (horario y corredor) y las etiquetará como simuladas. No afirmará que existen otros choferes disponibles sin datos conectados que lo respalden.

### 3. Casos rápidos y tolerancia a fallas

Agregar al bot dos botones identificables como casos de demo A y B. Cada uno carga origen, terminal, turno y hora ya definidos, consulta el mismo flujo de planificación y publica la selección activa al mapa. A representa llegada dentro de ventana diurna; B representa demora/paso nocturno y riesgo de multa o corredor crítico. Ambos quedan rotulados como ejemplos para no confundirlos con viajes reales.

Implementar caché local persistente o semilla versionada para respuestas de ruta/clima. Las consultas externas tendrán timeout de 3 segundos; ante timeout/error se devuelve el último dato válido o fixture del caso de demo, junto con una marca de procedencia (“caché/demo”). No se alterará el fallback del motor fuera de estas rutas de demo si implica presentar datos no disponibles como reales. Las teselas del mapa pueden seguir dependiendo de internet y el estado de esa limitación se documentará para el presentador.

### 4. Chequeo de balanza

Agregar un comando de Telegram que acepte dos enteros positivos: kg de Carta de Porte y kg de balanza. Responderá faltante absoluto y porcentaje respecto de Carta de Porte. Un faltante se marcará como anormal usando un umbral configurable; el reporte resumido se persistirá y aparecerá en el mapa como reporte comunitario pendiente, no como incidente confirmado. Si no es posible asociar el evento a una posición/tramo conocido del viaje, no atribuirlo a Andino o Circunvalación.

## Flujo de datos y límites

CSV de incidentes/fuentes y catálogo de paradas alimentan endpoints del mapa y los mensajes del bot. Los dos casos rápidos usan fixtures locales; los servicios externos se consultan con límite de 3 segundos y fallback rotulado. Los reportes y chequeos nuevos conservan origen, estado de verificación y vínculo al viaje cuando exista. No se registrará el peso reportado como hecho periodístico ni se sumará automáticamente a incidentes confirmados.

## Criterios de aceptación

1. El mapa muestra los tres KPIs y distingue valores desconocidos de ceros.
2. El panel de STOP explica la regla de dos horas sólo cuando la planificación da datos suficientes; el valor de carga muestra kg y fuente.
3. Al seleccionar un incidente se ve fecha, relato verificable, precisión disponible y enlace de fuente.
4. Para una llegada temprana, el bot devuelve una parada del catálogo como no verificada y una espera calculada; el convoy de demo queda rotulado como simulado.
5. Dos botones de Telegram ejecutan los casos A y B sin entrada manual adicional y actualizan el mapa.
6. Ruta/clima usan timeout de 3 segundos y fallback local claramente identificado.
7. El comando de balanza calcula valores y persiste un reporte pendiente sin clasificarlo como hecho confirmado.
8. Los textos distinguen evidencia publicada, reportes comunitarios, datos simulados y valores no disponibles.

## Verificación prevista

Revisar pruebas existentes de mapa, flujo del bot, antecedentes y persistencia. Añadir cobertura para cálculos de impacto, etiquetas de evidencia, selección de caso, timeout/fallback y cálculo/persistencia de balanza. Hacer una comprobación manual del guion de demo y que los endpoints sigan respondiendo sin servicios externos. No se fijan precios ni ubicaciones comerciales sin una fuente verificable.

## Decisiones pendientes dentro del alcance

- El precio del cereal no está en el repo; hasta que se aporte una fuente, no se mostrará conversión a pesos.
- No existe un listado validado de paradas pesadas; los registros iniciales deben verse como candidatos de demo sin afirmar que son seguros.
- El umbral de “faltante anormal” debe ser una constante configurable y visible; propuesta inicial para revisar: 2% de Carta de Porte.
