# Respuestas al jurado

Responder corto. Si no saben algo: "No lo medimos todavía".

## Negocio

**¿Quién paga?**
"Todavía no lo validamos. Creemos que no es el chofer sino quien pierde plata cuando falta cereal o se cae un turno: el transportista, el acopio o la aseguradora. Es una hipótesis y es lo primero que vamos a preguntar."

| Posible pagador (hipótesis) | Por qué podría pagar | Qué preguntarle |
|---|---|---|
| Transportista con flota | Turnos perdidos y carga faltante | ¿Cuántas veces por cosecha llegan fuera de turno? ¿Quién paga el faltante? |
| Acopio o cooperativa | Cereal que no llega completo | ¿Cuánto pierden hoy y quién lo absorbe? |
| Aseguradora | Menos siniestros | ¿Cubren faltante por boquilleo? ¿Qué dato les serviría? |

**¿Cuánto cobrarían?** "No definimos precio. Sin saber cuánto pierde cada uno, cualquier número sería inventado."

**¿Cuánto cuesta operarlo?** "Hoy la demo usa servidores públicos gratuitos y una computadora. Para usarlo en serio habría que contratar ruteo y alojamiento; no lo presupuestamos."

**¿En qué se diferencia del Stop 5.0?** "El Stop asigna el turno. Nosotros calculamos desde dónde estás a qué hora salir. No lo reemplazamos ni estamos conectados con él: el chofer elige su franja a mano."

**¿Y de Google Maps?** "Maps da tiempo de viaje. Nosotros lo cruzamos con el turno y la regla del anillo de 30 km."

## Qué es real y qué es simulado

**¿Qué es real?**
"La ruta y el tiempo salen de OSRM, el estado del turno aplica la regla del anillo, y los 3 robos del mapa son hechos publicados con fuente."

**¿Qué es simulado?**
- El **convoy**.
- Los **datos de ejemplo** que aparecen solo sin el motor real, rotulados "DATOS DE EJEMPLO".
- El reporte de respaldo con la tecla **R**, si se usa: decirlo en el momento.
- El **aviso de prueba**, si se usa el modo que lo adelanta.

**¿Qué es estimado o limitado?**
- Tiempo de **auto**, no de camión.
- Cruce del anillo calculado suponiendo velocidad pareja.
- Robos ubicados en el centro de cada localidad, no en el lugar del hecho.
- Solo la terminal COFCO PGSM; falta confirmar el acceso de camiones.
- Reportes sin verificar, guardados en SQLite; se ven en el mapa pero no se reenvían a otros choferes.

**¿Cómo calculan el riesgo?** "No lo calculamos. 3 hechos no alcanzan para un puntaje, y por eso dice SIN DATOS."

**¿Dónde está la IA?** "El producto no usa ningún modelo. Son reglas, rutas y datos publicados."

## Uso y confianza

**¿Cuánto tarda un camión cargado?** "No lo medimos. Hoy conviene salir con margen."

**¿Un chofer va a usar el celular manejando?** "El bot se usa parado, y al reportar recomienda que lo haga el acompañante."

**¿Y los reportes falsos?** "Se marcan sin verificar. Todavía no hay moderación."

**¿Qué hacen con la ubicación?** "Se usa para el cálculo y el reporte. El cálculo la envía a OSRM, un servicio externo. En esta demo no hay política de privacidad ni resguardo: habría que hacerlo antes de usarlo con choferes."

**¿Lo probaron con camioneros?** "Todavía no."

> Antes de presentar: si alguien del equipo sí habló con un camionero o con alguien del rubro, cambiar la última respuesta y la de "quién paga" con lo que dijo.
