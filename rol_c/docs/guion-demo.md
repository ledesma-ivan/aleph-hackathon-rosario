# Guion de demo (90 s) · Copiloto Cosecha

## Demo logística local (90 s)

1. (10 s) "El Stop 5.0 dice cuándo descargar. Copiloto Cosecha ayuda a decidir cuándo salir y por dónde ir."
2. (15 s) Mostrar arriba del mapa los KPIs: alertas recibidas; camiones activos y toneladas protegidas indican SIN DATOS mientras no haya telemetría/confirmación.
3. (15 s) Abrir el punto de Andino y el de Circunvalación: leer fecha, kilogramos si están documentados, precisión y fuente publicada.
4. (15 s) En Telegram tocar `Caso A · ventana de día`; el mapa recibe la planificación local de ejemplo.
5. (15 s) Tocar `Caso B · temprano/noche`; mostrar multa STOP, candidato RN 33 por verificar y convoy simulado.
6. (15 s) Enviar `/balanza 49300 43940`; explicar que el faltante suma un reporte pendiente y no se atribuye automáticamente a un tramo.
7. (5 s) "Llegá a puerto con toda la carga."

**Si algo tarda más de 10 s:** "les muestro la grabación". No depurar en vivo.
**Decir qué es simulado o no está conectado:** casos A/B, rutas semilla, convoy y candidato de parada; clima SIN DATOS; ubicación de incidentes aproximada al corredor/localidad. No hay precio de cereal verificable para mostrar pesos.

## Demo con motor real (90 s)

## Antes de subir

- Prender el cálculo, el mapa y **un solo** bot, con el motor real (`MOTOR_REAL=1`). Si el mensaje dice "DATOS DE EJEMPLO", está mal configurado.
- Hacer una consulta de ensayo: Rafaela → COFCO PGSM → **📅 Mañana** → **🌅 Mañana 06–08**. El 28/11 a las 15:00 dio:
  `🟢 EN VENTANA · Salí mañana 03:19 → anillo 30 km 05:33 (estimado) → llegás 06:00–06:30 · Tiempo estimado en auto 2 h 41 · riesgo SIN DATOS`
- El mensaje termina con `Consulta HH:MM:SS · código`. Si agrega "El mapa no confirmó la actualización", el mapa no la recibió: revisarlo antes de subir.
- Usar el celular (la ubicación no se comparte igual desde la compu).
- Grabar el video de respaldo con este mismo recorrido.

## Guion

| Tiempo | Qué se hace | Qué se dice |
|---|---|---|
| 0–15 s | Mapa, abrir el punto de Pueblo Andino | "En agosto de 2026, a un camión le sacaron 5.360 kilos de cereal en la autopista Rosario–Santa Fe. Está publicado, y acá está la fuente." |
| 15–25 s | | "El Stop 5.0 te dice cuándo descargar. Copiloto Cosecha te dice a qué hora salir." |
| 25–50 s | Celular: Nueva bajada → Rafaela → COFCO PGSM → 📅 Mañana → 🌅 Mañana 06–08 | "Tocás tu pueblo, la terminal, el día y la franja. Salís 03:19 y cruzás el anillo de 30 km dentro de lo permitido. El tiempo está calculado como auto." |
| 50–55 s | Tocar **🔔 Avisame cuándo salir** | "Y a esa hora te escribe." |
| 55–62 s | Proyector | "En el mapa está la hora de salida, la ruta calculada, el anillo y los robos publicados." |
| 62–82 s | Celular: Reportar ataque → Boquilleo → Mi ubicación | "Si ves algo, lo reportás y aparece en el mapa, marcado sin verificar." |
| 82–90 s | | "El riesgo por tramo todavía no lo calculamos, y por eso el bot dice SIN DATOS. Es lo que sigue." |

Leer la hora de salida que muestre la pantalla, no la de esta hoja.

## No tocar en la demo

- **⏪ 1 h antes / ⏩ 1 h después:** funcionan, pero no entran en los 90 s.
- **🚛 Convoy:** es simulado. Si preguntan, decirlo.

## Si algo falla

- Más de 10 s sin respuesta, o "No pude calcular": "les muestro la grabación". No depurar en vivo.
- El reporte no aparece en el mapa: tecla **R** en el mapa, y **aclarar que es un reporte de prueba**.
- El aviso programado: no esperar a que llegue. Para mostrarlo está el modo de prueba (`AVISO_PRUEBA_SEG`), que lo rotula como prueba.

## Qué decir que es real y qué no

| Real | Limitado | No está |
|---|---|---|
| Ruta y tiempo de OSRM | Perfil de auto, no de camión | Puntaje de riesgo |
| Estado Stop y cruce del anillo | El cruce es estimado | Ruta alternativa o segura |
| 3 robos publicados, con fuente | Ubicados en el centro de cada localidad | Parada segura |
| Reportes desde el bot | Sin verificar, guardados en SQLite | Convoy (solo simulado) |
| Aviso de salida | En memoria: se pierde si se reinicia el bot | Otras terminales además de COFCO PGSM |
| Hora de salida en el mapa | Es la de la última consulta | |

## Preguntas del jurado

Ver [respuestas-jurado.md](respuestas-jurado.md).
