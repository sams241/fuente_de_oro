# Frontend Fuente de Oro (React + Vite)

Interfaz web del sistema de inventarios, **pensada primero para el celular**. Estado actual (entrega 5.2): base del proyecto,
inicio de sesión, inicio (resumen), existencias y **catálogos** (productos, proveedores y tiendas: buscar, crear, editar,
desactivar y reactivar). Las demás pantallas llegan en las siguientes entregas (ver "Plan").

## Requisitos
- **Node.js 20 o superior** (probado con 22). Descárgalo de https://nodejs.org (versión LTS). Comprueba con `node --version`.
- El **backend** funcionando (ver `../backend/README.md`) con un usuario administrador creado.

## Instalación (dentro de `frontend/`)
```bash
npm ci                   # instala exactamente las versiones de package-lock.json
cp .env.example .env     # Windows: copy .env.example .env   (solo si tu backend NO está en http://127.0.0.1:8000)
```

## Ejecutar en desarrollo
1. Arranca MySQL y el backend (`uvicorn app.main:app --reload` en `backend/`).
2. En `frontend/`:
```bash
npm run dev
```
3. Abre **http://localhost:5173** (con `localhost`, **no** con `127.0.0.1`: el backend solo permite ese origen).

> **Si ves "No se pudo conectar con el servidor"**: revisa que el backend esté encendido y que en el `.env` del **backend**
> `CORS_ORIGINS` incluya `http://localhost:5173`. Si abres la interfaz con otra dirección o puerto, agrégala allí (separadas por comas).

## Comandos
| Comando | Qué hace |
|---|---|
| `npm run dev` | Servidor de desarrollo con recarga automática (puerto 5173). |
| `npm test` | Pruebas de componentes y de la API (164 pruebas, con revisión de accesibilidad). No necesitan backend. |
| `npm run contract` | **Pruebas de contrato** contra el backend real (ver abajo). |
| `npm run build` | Genera la versión de producción en `dist/`. |
| `npm run preview` | Sirve `dist/` para probar la versión de producción. |

## Pruebas de contrato (interfaz <-> backend real)
Usan el mismo código de la interfaz contra el backend verdadero y comprueban que las respuestas tengan los campos y tipos que
las pantallas leen. Si el backend cambia algo y rompe la interfaz, fallan aquí (25 pruebas). Son de **solo lectura**: los errores que comprueban
(validación, nombre repetido, id inexistente) no escriben nada. Con el backend encendido y datos cargados:
```bash
# Linux/macOS
CONTRACT_PASSWORD=su-clave npm run contract
# Windows (PowerShell)
$env:CONTRACT_PASSWORD="su-clave"; npm run contract
```
Variables opcionales: `CONTRACT_USER` (por defecto `admin`) y `VITE_API_URL`. Sin `CONTRACT_PASSWORD` se omiten.

## Auditoría opcional en navegador real
`tests/e2e/auditoria.py` abre Chromium, recorre las pantallas (incluidos los catálogos, en solo lectura) en celular, tablet y escritorio,
revisa accesibilidad y contraste con axe-core, tamaños táctiles, que el foco no quede tapado por las barras fijas, que ningún botón
parta su texto, sin conexión, sesión vencida y teclado, y guarda capturas. No hace falta para desarrollar; las
instrucciones están en el encabezado del archivo.

## Estructura
```
src/
  main.jsx, App.jsx          # arranque y rutas
  config.js                  # URL del backend (VITE_API_URL)
  api/
    client.js                # único lugar que hace fetch: token, errores uniformes (ApiError), timeout, cancelación
    auth.js inventario.js pedidos.js reportes.js catalogos.js   # una función por endpoint
  auth/                      # sesión: AuthContext, RequireAuth, storage (dónde se guarda el token)
  catalogos/                 # config.js (campos y textos de cada catálogo) y validar.js (reglas = las del backend, en español)
  hooks/                     # useAsync, useListaPaginada («Ver más»), useDebounce, useOnline, useTitulo
  components/ui/             # Button, Field, Card/Badge, Feedback, Segmentado (filtro), Confirmacion, Spinner
  layout/AppLayout.jsx       # cabecera + navegación (abajo en celular, lateral en escritorio)
  pages/                     # Login, Home, Existencias, NotFound
  pages/catalogos/           # Hub, Lista y Formulario (una sola versión que usan los tres catálogos)
  styles/                    # tokens.css (colores, espacios), base, components, layout, pages
  utils/format.js            # dinero ($ 20.000), números, fechas en hora de Colombia
  test/                      # utilidades de prueba: API simulada y datos de ejemplo
tests/contract/              # pruebas contra el backend real
docs/UX.md                   # decisiones de diseño y por qué
```

## Convenciones para agregar una pantalla
1. **Función de API** en `src/api/<modulo>.js` (una por endpoint, usando `request`).
2. **Página** en `src/pages/`, cargando datos con `useAsync((signal) => miLlamada({ signal }), [])` y manejando **siempre los tres
   estados**: cargando (`Skeleton`), error (`EstadoError` con reintento) y vacío (`EstadoVacio`).
3. **Ruta** en `src/App.jsx` y, si es una sección principal, entrada en `SECCIONES` de `src/layout/AppLayout.jsx`
   (solo si la pantalla existe: nada de enlaces a páginas vacías).
4. **Prueba** con `mockApi` y `renderizarApp` (ver `src/pages/Home.test.jsx`) y, si consume un endpoint nuevo, una prueba de
   contrato en `tests/contract/`.
5. Todo lo que se toca mide **≥ 48 px**; los errores llevan **texto** (no solo color); los formularios usan `Field`.

## Agregar otro catálogo
Los catálogos (productos, proveedores, tiendas) comparten las mismas pantallas. Para sumar otro con las mismas operaciones
(listar, consultar, crear, actualizar y desactivar): agrega su API en `src/api/catalogos.js` y un objeto en `src/catalogos/config.js`
con sus campos (con los mismos máximos que el backend) y sus textos. Las rutas, la lista y el formulario aparecen solos.

## Seguridad
- El token se guarda en `localStorage` (ver `docs/UX.md` para la decisión y sus riesgos).
- Las variables `VITE_*` quedan visibles en el navegador: **nunca** pongas contraseñas ni claves ahí.
- Al desplegar: servir solo por HTTPS y añadir una política de seguridad de contenido (CSP). Pendiente para la fase de despliegue.

## Plan de las siguientes entregas
| Entrega | Contenido |
|---|---|
| **5.2** ✅ | Catálogos: productos, proveedores y tiendas (listar, crear, editar, desactivar). |
| **5.3** | Compras y traslados (formularios con varias líneas y valores por defecto). |
| **5.4** | Pedidos y **entregas** (la pantalla más importante: con clave de idempotencia y aviso de saldo negativo). |
| **5.5** | Historial de movimientos y reporte de ventas; pulido, modo alto contraste e instalable (PWA). |
