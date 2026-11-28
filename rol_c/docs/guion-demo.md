# Guion de demo (90 s) · Copiloto Cosecha

## Antes de subir

- Prender el cálculo, el mapa y **un solo** bot, con el motor real (`MOTOR_REAL=1`). Si el mensaje dice "DATOS DE EJEMPLO", está mal configurado.
- Hacer una consulta de ensayo: Rafaela → COFCO PGSM → **Mañana 06–08**. El 28/11 a las 14:05 dio:
  `🟢 EN VENTANA · Salí mañana 03:19 → anillo 30 km 05:33 (estimado) → llegás 06:00–06:30 · Viaje estimado 2 h 41 · riesgo SIN DATOS`
- Usar el celular (la ubicación no se comparte igual desde la compu).
- Grabar el video de respaldo con este mismo recorrido.

## Guion

| Tiempo | Qué se hace | Qué se dice |
|---|---|---|
| 0–15 s | Mapa, abrir el punto de Pueblo Andino | "En agosto de 2026, a un camión le sacaron 5.360 kilos de cereal en la autopista Rosario–Santa Fe. Está publicado, y acá está la fuente." |
| 15–25 s | | "El Stop 5.0 te dice cuándo descargar. Copiloto Cosecha te dice a qué hora salir." |
| 25–50 s | Celular: Nueva bajada → Rafaela → COFCO PGSM → Mañana 06–08 | "Tocás tu pueblo, la terminal y tu turno. Salís 03:19 y cruzás el anillo de 30 km dentro de lo permitido. El tiempo está calculado como auto." |
| 50–55 s | Tocar **🔔 Avisame cuándo salir** | "Y a esa hora te escribe." |
| 55–62 s | Proyector | "En el mapa está la ruta calculada, el anillo y los robos publicados." |
| 62–82 s | Celular: Reportar ataque → Boquilleo → Mi ubicación | "Si ves algo, lo reportás y aparece en el mapa, marcado sin verificar." |
| 82–90 s | | "El riesgo por tramo todavía no lo calculamos, y por eso el bot dice SIN DATOS. Es lo que sigue." |

Leer la hora de salida que muestre la pantalla, no la de esta hoja.

## No tocar en la demo

- **🅿️ Parada segura:** responde que no tiene datos.
- **⏪ 1 h antes / ⏩ 1 h después:** puede mostrar 🟢 junto con "llega antes del inicio del turno", y confunde.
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
| Reportes desde el bot | Sin verificar, en memoria | Convoy (solo simulado) |
| Aviso de salida | En memoria: se pierde si se reinicia el bot | Otras terminales además de COFCO PGSM |

## Preguntas probables

- **¿Dónde está la IA?** "Hoy no usamos ningún modelo. Son reglas del Stop, rutas y datos publicados."
- **¿Cómo calculan el riesgo?** "Todavía no. Tenemos 3 hechos publicados, que no alcanzan para un puntaje."
- **¿Cuánto tarda un camión?** "No lo medimos; hoy es el tiempo de un auto, así que conviene salir con margen."
- **¿Y los reportes falsos?** "Se muestran como sin verificar."
- **¿Los reportes les llegan a otros choferes?** "No todavía. Se ven en el mapa."
- **¿Quién paga?** "No lo validamos todavía."
