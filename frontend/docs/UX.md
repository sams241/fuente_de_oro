# Decisiones de UX/UI y por qué

Este documento explica **qué se diseñó y por qué**, y qué falta añadir en las próximas entregas. Sirve para tomar decisiones
coherentes cuando se agreguen pantallas.

## Contexto de uso (de donde salen todas las decisiones)
- **Una sola persona** (el administrador, que también conduce el camión) usa la aplicación.
- La usa sobre todo **desde el celular, en ruta**: de pie, a menudo con **una mano**, **al sol** y con **señal inestable**.
- La pantalla más crítica será **registrar una entrega**; las demás (inicio, existencias, reportes) son de consulta.
- Un error aquí cuesta dinero (inventario duplicado, entrega que no quedó registrada), así que **prevenir errores pesa más que la estética**.

## Principios aplicados

| Principio | Qué se hizo | Por qué |
|---|---|---|
| **Celular primero** | Se diseña para 390 px y se amplía: en pantallas ≥ 900 px la navegación pasa de abajo a una barra lateral. | Es donde se usará. Empezar por lo pequeño obliga a priorizar. |
| **Ley de Fitts** (lo importante, grande y cerca) | Navegación **abajo**, al alcance del pulgar. Todo lo que se toca mide **≥ 48 px** de alto (verificado en navegador real). Botones principales a todo el ancho. | Con una mano, al sol y de pie, un botón pequeño se falla. |
| **Visibilidad del estado del sistema** | Esqueletos de carga (muestran la forma de lo que viene), botones con progreso, "Actualizado a las 10:40", aviso de **sin conexión**. | El usuario siempre debe saber si la app está trabajando, si los datos son recientes y si hay internet. |
| **Prevención de errores** | El botón se bloquea mientras envía (un doble toque no envía dos veces); validación en línea con foco en el primer error; la clave rechazada se borra. Las entregas llevarán una clave de idempotencia (ya soportada por el backend). | Un doble toque con mala señal es el error más probable en ruta. |
| **Recuperación de errores** | Cada error dice **qué pasó y qué hacer** ("No se pudo conectar... Revisa tu conexión") y ofrece **Reintentar**. Si falla una actualización, **se conservan los datos que ya se veían**. | Un error sin salida deja al usuario atascado; perder los datos en pantalla por un fallo de red es peor que mostrarlos con una advertencia. |
| **Resiliencia por bloques** | Cada tarjeta de Inicio carga por separado: si falla una, las demás funcionan. | Una falla parcial no debe tumbar toda la pantalla. |
| **Reconocer antes que recordar** | Etiquetas **siempre visibles** (no solo placeholders), mensajes con el siguiente paso ("Completo: falta cerrarlo", "registra la compra o el traslado que falta"). | El usuario no debería tener que acordarse de qué hacer. |
| **Consistencia** | Un solo sistema de componentes y variables de diseño (`src/styles/tokens.css`, `src/components/ui`); todos los estados (cargando / error / vacío) se ven igual en todas las pantallas. | Lo aprendido en una pantalla sirve en las demás. |
| **Jerarquía visual** | Las cifras importantes son grandes y en negrita; un solo color de acción (verde); el dorado es solo acento de marca. | Que lo más importante se vea primero, de un vistazo y al sol. |
| **Ley de Hick** (menos opciones) | La navegación solo lista pantallas que **existen** (hoy 2): ningún enlace lleva a una página vacía. | Menos opciones, decisiones más rápidas; y no se promete lo que no está. |
| **Estados vacíos que enseñan** | "Aún no hay ventas este mes — se cuentan cuando registras una entrega." | Un hueco en blanco parece un fallo; una explicación guía. |

## Patrones de los catálogos (5.2) y por qué
| Patrón | Qué se hizo | Por qué |
|---|---|---|
| **Una sola versión para tres catálogos** | Lista y formulario configurables (`src/catalogos/config.js`). | Consistencia total y menos código que mantener: lo aprendido en Productos sirve en Tiendas. |
| **Búsqueda y filtro guardados en la URL** | `?q=prim&estado=inactivos`; al abrir un registro y volver atrás, la búsqueda sigue ahí. | Con el celular se navega mucho "adelante y atrás"; perder la búsqueda cada vez es frustrante. |
| **Búsqueda con retardo (350 ms)** | Se consulta cuando dejas de escribir, no en cada tecla. | Menos tráfico y menos parpadeo con señal débil. |
| **Filtro segmentado Activos / Inactivos / Todos** | Tres opciones grandes siempre visibles (radios nativos: funcionan con flechas del teclado). Por defecto, activos. | Reconocer antes que recordar: no hay que abrir un menú. Lo normal (activos) está listo sin hacer nada. |
| **Desactivar en vez de borrar, con confirmación en la página** | Panel rojo con la consecuencia explicada ("su historial se conserva, puedes reactivarlo"). El foco empieza en **Cancelar**; el panel se lleva completo a la vista. **Reactivar** no pide confirmación. | Prevención de errores: borrar sería irreversible; desactivar no. Confirmar solo lo que destruye, no lo reversible. |
| **Valores de edición enviados solo si cambiaron** | "No hiciste ningún cambio." en lugar de un botón apagado sin explicación. | Un botón deshabilitado no dice por qué; un mensaje sí. |
| **Errores junto al campo, con foco** | Validación local con las mismas reglas del backend y, si el servidor discrepa, su mensaje se muestra en el campo (ya traducido). Teclado numérico para teléfonos. | El usuario ve y arregla el problema sin buscarlo; escribir en el celular cuesta. |
| **"Ver más" en vez de páginas** | Se cargan de 20 en 20; un fallo al pedir más no borra lo ya cargado. | Más natural al deslizar con el pulgar que números de página. |
| **Foco nunca tapado por las barras fijas** | `scroll-padding` global y verificación automática. | En el celular, la barra inferior fija taparía el campo o botón enfocado (WCAG 2.4.11). |

## Accesibilidad (verificada automáticamente, no supuesta)
- **Contraste**: todo el texto cumple WCAG AA (≥ 4,5:1; los bordes de campos y botones ≥ 3:1). Ejemplos medidos: texto principal sobre fondo 14,1:1; blanco sobre el verde de los botones 6,3:1; texto de aviso sobre fondo dorado 8,2:1. Las auditorías con axe-core en navegador real (que sí mide el contraste) dan **0 violaciones** en login, inicio y existencias, en celular, tablet y escritorio.
- **No solo color**: un saldo negativo se marca con color rojo **y** con el texto "⚠ negativo" y un aviso; las insignias dicen su estado con palabras.
- **Teclado y foco**: todo se puede usar con teclado; el foco siempre se ve (anillo dorado de 3 px); enlace "Saltar al contenido".
- **Lectores de pantalla**: errores con `role="alert"` (se anuncian solos), campos con etiqueta y ayuda enlazadas, la sección actual con `aria-current`, título de pestaña por pantalla, idioma `es`.
- **Nombre accesible = texto visible**: el botón "Salir" conserva su texto (oculto visualmente en el celular, donde solo se ve el icono) para que quien usa **comandos de voz** pueda decir "Salir" (WCAG 2.5.3). Esto lo detectó la auditoría en navegador real.
- **Móvil**: campos de 16 px (evita el zoom automático de iOS), respeta las zonas seguras (notch y barra inferior), respeta "reducir movimiento", sin scroll horizontal hasta en 320 px.

## Seguridad y sesión
- El token de sesión se guarda en `localStorage` (`src/auth/storage.js`). **Por qué no `sessionStorage`**: en el celular el navegador cierra pestañas todo el tiempo y habría que iniciar sesión a cada rato. **Riesgo**: un script malicioso podría leerlo (XSS). **Mitigación**: no se usa `dangerouslySetInnerHTML`, no se cargan scripts de terceros y, al desplegar, se añadirá una política de seguridad de contenido (CSP). El almacenamiento está aislado en un archivo para cambiarlo fácilmente.
- La sesión dura 12 h. Si vence (o el servidor la rechaza, o se cambió la contraseña), la app vuelve al login **con un aviso claro** y recuerda a qué pantalla se iba.
- Sin conexión al abrir la app, se confía en la sesión guardada (aún vigente) en vez de sacar al usuario.

## Qué falta añadir (y por qué)
| Pendiente | Por qué importa |
|---|---|
| **Pantalla de entrega** (la más importante): flujo por pasos, botón grande "Entregar", resumen antes de confirmar, clave `Idempotency-Key` generada al abrir la pantalla, manejo del aviso de saldo negativo con confirmación explícita. | Es la operación diaria, en ruta, con mala señal. Debe ser casi imposible equivocarse o duplicar. |
| **Acción principal siempre a mano** (p. ej. botón "Entregar" fijo sobre la navegación). | Fitts: lo más frecuente debe costar un toque. |
| **Pedidos, compras y traslados** con formularios cortos y valores por defecto (fecha de hoy, precio acordado). | Menos escritura en el celular = menos errores. |
| **Alto contraste / modo claro reforzado** para uso al sol y, opcionalmente, **modo oscuro**. | La pantalla se usa a la intemperie. |
| **Instalable (PWA)** y, si se confirma la necesidad, cola de entregas sin conexión. | Abrir como una app y tolerar zonas sin señal. |
| Quitar la redundancia entre el aviso "sin conexión" y el error de carga cuando ocurren a la vez. | Menos ruido visual. |
