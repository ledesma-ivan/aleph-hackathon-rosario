# Spec: rediseño del mapa (para la sesión 2)

28/11, 14:35. Corte de funcionalidades: 15:00. El rediseño completo se estima en 60 a 90 minutos, así que va por etapas; cada una deja el mapa usable.

**Idea:** que desde el fondo de la sala se entienda en 3 segundos a qué hora salir, y que un reporte se note.

No se agregan promesas: sin puntaje de riesgo, ruta segura ni parada. Se mantiene "SIN DATOS", "estimado en auto" y "sin verificar".

## Etapa 1: la hora de salida protagonista (antes de las 15:00)

**Datos.** Hoy el mapa no recibe la hora de salida.
- `bot/clientes.py` (`avisar_terminal`): enviar además `salida` (`hora_sugerida_salida`), `llegada` (`rango_llegada`), `estado` (`estado_stop`) y `salida_pasada`.
- `mapa/app.py` (`_activa` y `cambiar_activa`): guardar y devolver esos campos.

**Tarjeta principal**, primera del panel, igual para la consulta del bot y para el clic en una localidad:

```
MARCOS JUÁREZ → COFCO PGSM
SALÍ                          12 px de aire, etiqueta chica
03:19                         96 px, negrita, ámbar
mañana                        día, siempre visible
⭕ Anillo 05:33   🏭 Llegás 06:00–06:30      24 px
[ 🟢 EN VENTANA ]             color + palabra
159,8 km · 1 h 52 (estimado en auto) · Riesgo: SIN DATOS    16 px
```

(Las horas son ilustrativas del formato.)

- Estados: 🟢 `EN VENTANA`, 🟡 `MUY TEMPRANO`, 🔴 `FUERA DE TURNO`; sin estado, `SIN DATOS`.
- Con `salida_pasada`: mostrar "SALÍ YA".
- Sin consulta: "Consultá desde el bot o tocá una localidad".
- Kilómetros con `toLocaleString('es-AR')`.

**Superposiciones.**
- Cartel de COFCO hacia arriba (`direction:'top'`) para no tapar la ruta.
- `fitBounds` con más margen a la izquierda, para que no se corten los nombres.

## Etapa 2: panel y colores

- Panel con fondo verde `#14532d`; tarjeta principal en blanco o verde más oscuro, con contraste de 4,5:1 como mínimo. Sobre blanco no usar texto ámbar: en ese caso, la hora va en verde.
- Mapa apagado, sin depender de la clave de CARTO: `.leaflet-tile-pane{filter:grayscale(.85) brightness(1.05) contrast(.95)}`. El filtro no debe afectar rutas ni marcadores.
- Ruta elegida: azul `#1d4ed8`, 8 px, con borde blanco de 12 px debajo. Otras rutas: 3 px, opacidad 0,45.
- Localidades: reemplazar los seis botones por una fila compacta de chips o un `select`; marcar la activa también cuando viene del bot.
- Leyenda: 16 px, con muestras dibujadas con el grosor y trazo reales.
- Antecedentes: lista compacta de 3 renglones que entre sin desplazar a 1366×768; cada fila como `button`, con el enlace aparte.
- Pie: resumir y subir a 16 px.

## Etapa 3: el momento del reporte

- Al llegar un reporte nuevo (no en la primera carga): franja magenta sobre el mapa por 6 s, "🚨 Nuevo reporte · Boquilleo · sin verificar", más el latido que ya existe.
- Contador en 0: "Esperando reportes del bot".
- `aria-live="polite"` en la franja.
- Con `prefers-reduced-motion`, sin latido ni vuelo del mapa.

## Si a las 15:00 no está

Queda solo lo terminado. La etapa 1 incompleta (datos sin tarjeta o al revés) no se entrega: volver a la versión anterior.

## Cómo verificar

1. `tests.test_flujo` en `TODO OK` (con `PYTHONUTF8=1`).
2. Reiniciar mapa y bot; consultar Rafaela → COFCO PGSM → Mañana 06–08: la hora del mapa coincide con la del bot.
3. Mandar un reporte desde el celular: aparece la franja.
4. Mirar a 1366×768 y en el proyector: nada cortado.
5. El mapa publicado por túnel sigue siendo de solo lectura.
