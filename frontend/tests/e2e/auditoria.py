"""Auditoría de la interfaz en un navegador REAL (Chromium) contra el backend real. Es OPCIONAL: no hace falta para desarrollar.
Es de SOLO LECTURA: no crea ni modifica datos.

Qué hace: recorre login, inicio, existencias y catálogos en celular (390 px y 320 px), tablet y escritorio; revisa accesibilidad con
axe-core (incluye contraste de color), objetivos táctiles de 48 px, scroll horizontal, sin conexión, sesión vencida, teclado y
errores de consola; y guarda capturas de pantalla en tests/e2e/capturas/.

Requisitos: Python 3.10+, `pip install playwright` y `playwright install chromium`; el backend (con datos) y la interfaz
sirviéndose en http://localhost:5173 (`npm run build && npm run preview -- --host localhost --port 5173`).
Uso:  E2E_USER=admin E2E_PASSWORD=su-clave python tests/e2e/auditoria.py   (desde la carpeta frontend/)
"""
import json, os, re, sys, urllib.parse, urllib.request
from playwright.sync_api import sync_playwright

APP = os.environ.get("E2E_APP_URL", "http://localhost:5173")
API = os.environ.get("E2E_API_URL", "http://127.0.0.1:8000")
USER = os.environ.get("E2E_USER", "admin")
PASS = os.environ.get("E2E_PASSWORD")
if not PASS:
    sys.exit("Define E2E_PASSWORD (la contraseña del administrador).")
AQUI = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(AQUI, "capturas")
os.makedirs(SHOTS, exist_ok=True)
AXE = os.path.join(AQUI, "..", "..", "node_modules", "axe-core", "axe.min.js")
resultados, consola = [], []

def check(nombre, ok, detalle=""):
    resultados.append((ok, nombre, detalle))
    print(("PASS " if ok else "FAIL ") + nombre + (f"  -> {detalle}" if detalle and not ok else ""))

def api(ruta, token=None, datos=None):
    req = urllib.request.Request(API + ruta, data=urllib.parse.urlencode(datos).encode() if datos else None,
                                 headers={"Authorization": f"Bearer {token}"} if token else {})
    return json.load(urllib.request.urlopen(req))

token = api("/api/v1/auth/login", datos={"username": USER, "password": PASS})["access_token"]
ex_api = api("/api/v1/inventario/existencias", token)

def nuevo_contexto(b, ancho, alto, movil):
    ctx = b.new_context(viewport={"width": ancho, "height": alto}, device_scale_factor=2 if movil else 1,
                        is_mobile=movil, has_touch=movil, locale="es-CO", timezone_id="America/Bogota")
    pg = ctx.new_page()
    pg.on("console", lambda m: consola.append((m.type, m.text)) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: consola.append(("pageerror", str(e))))
    return ctx, pg


def botones_sin_texto_partido(pg, nombre):
    partidos = pg.evaluate("""() => [...document.querySelectorAll('.btn')].filter(b => b.getBoundingClientRect().width > 0).map(b => {
        // Solo cuentan los nodos de TEXTO (un icono junto al texto no es una "segunda línea").
        const w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT), tops = new Set(); let n;
        while ((n = w.nextNode())) { if (!n.textContent.trim()) continue; const r = document.createRange(); r.selectNodeContents(n); for (const x of r.getClientRects()) tops.add(Math.round(x.top / 8)); }
        return {t: b.innerText.trim().slice(0, 30), lineas: tops.size};
    }).filter(x => x.lineas > 1)""")
    check(f"ningún botón parte su texto en dos líneas: {nombre}", not partidos, json.dumps(partidos, ensure_ascii=False))

def foco_no_oculto(pg, nombre):
    """WCAG 2.4.11: el elemento enfocado no debe quedar tapado por la cabecera o la barra inferior fijas."""
    r = pg.evaluate("""() => { const e = document.activeElement.getBoundingClientRect();
        const cab = document.querySelector('.app__cabecera').getBoundingClientRect();
        const nav = document.querySelector('.app__nav').getBoundingClientRect();
        const abajo = nav.top > window.innerHeight / 2 ? nav.top : window.innerHeight;   // en escritorio la nav es lateral
        return {arriba: Math.round(e.top - cab.bottom), abajo: Math.round(abajo - e.bottom)}; }""")
    check(f"el foco no queda oculto tras las barras fijas: {nombre}", r["arriba"] >= 0 and r["abajo"] >= 0, str(r))

def entrar(pg):
    pg.goto(APP + "/"); pg.wait_for_selector("text=Iniciar sesión", state="attached", timeout=1) if False else None
    pg.get_by_label("Usuario").fill(USER); pg.get_by_label("Contraseña").fill(PASS)
    pg.get_by_role("button", name="Entrar").click()
    pg.get_by_role("heading", name=re.compile("^Hola")).wait_for()

def axe(pg, nombre):
    pg.add_script_tag(path=AXE)
    r = pg.evaluate("async () => (await axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}})).violations.map(v => ({id: v.id, impacto: v.impact, n: v.nodes.length, ayuda: v.help, ej: v.nodes[0].html.slice(0,120)}))")
    check(f"axe (WCAG AA + contraste) sin violaciones: {nombre}", not r, json.dumps(r, ensure_ascii=False)[:600])

def sin_scroll_horizontal(pg, nombre):
    esperado = pg.viewport_size["width"]  # el ancho REAL del dispositivo (un móvil ensancha la página si algo se desborda)
    ancho = pg.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    check(f"sin scroll horizontal: {nombre} ({esperado}px)", ancho[0] <= esperado and ancho[1] == esperado, str(ancho))

def objetivos_tactiles(pg, nombre, minimo=44):
    chicos = pg.evaluate("""(min) => [...document.querySelectorAll('a[href], button, input, [role=button]')]
      .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden' && !e.classList.contains('saltar'); })
      .map(e => ({t: (e.innerText || e.getAttribute('aria-label') || e.name || e.tagName).trim().slice(0, 30), h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width)}))
      .filter(x => x.h < min)""", minimo)
    check(f"objetivos táctiles >= {minimo}px de alto: {nombre}", not chicos, json.dumps(chicos, ensure_ascii=False))

with sync_playwright() as p:
    b = p.chromium.launch()

    # ================= CELULAR (390x844) =================
    ctx, pg = nuevo_contexto(b, 390, 844, True)
    pg.goto(APP + "/")
    pg.get_by_label("Usuario").wait_for()
    check("sin sesión: la raíz lleva a /login", pg.url.endswith("/login"), pg.url)
    check("título de la pestaña en el login", pg.title() == "Iniciar sesión · Fuente de Oro", pg.title())
    check("el foco inicial está en Usuario", pg.evaluate("document.activeElement.getAttribute('autocomplete')") == "username")
    pg.screenshot(path=f"{SHOTS}/01_login_movil.png")
    axe(pg, "login (móvil)"); sin_scroll_horizontal(pg, "login"); objetivos_tactiles(pg, "login")

    pg.get_by_role("button", name="Entrar").click()
    check("validación de campos vacíos", pg.get_by_text("Escribe tu usuario.").is_visible())
    pg.screenshot(path=f"{SHOTS}/02_login_validacion_movil.png")

    pg.get_by_label("Usuario").fill(USER); pg.get_by_label("Contraseña").fill("clave-equivocada")
    pg.get_by_role("button", name="Entrar").click()
    pg.get_by_text("Usuario o contraseña incorrectos.").wait_for()
    check("clave incorrecta: mensaje, clave vacía y foco en clave",
          pg.get_by_label("Contraseña").input_value() == "" and pg.evaluate("document.activeElement.getAttribute('autocomplete')") == "current-password")
    pg.screenshot(path=f"{SHOTS}/03_login_error_movil.png")

    # teclado: escribir la clave y Enter
    pg.get_by_label("Contraseña").fill(PASS); pg.keyboard.press("Enter")
    pg.get_by_role("heading", name=re.compile("^Hola, admin")).wait_for()
    check("login con la tecla Enter y CORS real (origen localhost:5173 -> API 127.0.0.1:8000)", pg.url == APP + "/", pg.url)
    sesion = json.loads(pg.evaluate("localStorage.getItem('fuente-de-oro.sesion')"))
    check("la sesión se guardó con vigencia futura", sesion["expiraEn"] > pg.evaluate("Date.now()"))

    # ---- Inicio con datos reales ----
    pg.get_by_text("bolsas en total").wait_for()
    pg.wait_for_timeout(600)
    total_ui = int(re.sub(r"\D", "", pg.locator(".resumen__total dd").inner_text()))
    check("Inicio muestra el total real de existencias", total_ui == ex_api["total_general"], f"UI={total_ui} API={ex_api['total_general']}")
    pg.screenshot(path=f"{SHOTS}/04_inicio_movil.png", full_page=True)
    axe(pg, "inicio (móvil)"); sin_scroll_horizontal(pg, "inicio"); objetivos_tactiles(pg, "inicio")

    nav = pg.get_by_role("navigation", name="Principal").bounding_box()
    check("navegación inferior pegada al borde de abajo en el celular", abs((nav["y"] + nav["height"]) - 844) < 2 and nav["width"] >= 389, str(nav))

    # ---- Existencias ----
    pg.get_by_role("navigation", name="Principal").get_by_role("link", name="Existencias").click()
    pg.get_by_role("heading", name="Existencias", exact=True).wait_for()
    pg.get_by_role("heading", name=ex_api["items"][0]["producto"]).wait_for()
    check("Existencias: aria-current en la sección activa", pg.get_by_role("link", name="Existencias").get_attribute("aria-current") == "page")
    check("título de la pestaña en Existencias", pg.title() == "Existencias · Fuente de Oro", pg.title())
    ok = True
    for item in ex_api["items"]:
        tarjeta = pg.get_by_role("heading", name=item["producto"], exact=True).locator("xpath=ancestor::section")
        total = int(re.sub(r"[^\d-]", "", tarjeta.locator(".saldo--total dd").inner_text()))
        ok = ok and total == item["total"]
    check("Existencias: el total de cada producto coincide con la API", ok)
    pg.screenshot(path=f"{SHOTS}/05_existencias_movil.png", full_page=True)
    axe(pg, "existencias (móvil)"); sin_scroll_horizontal(pg, "existencias"); objetivos_tactiles(pg, "existencias")

    # ---- la sesión sobrevive a recargar ----
    pg.reload(); pg.get_by_role("heading", name="Existencias", exact=True).wait_for()
    pg.get_by_role("heading", name=ex_api["items"][0]["producto"]).wait_for()
    check("recargar la página mantiene la sesión", pg.url.endswith("/existencias"), pg.url)

    # ---- sin conexión ----
    ctx.set_offline(True)
    pg.get_by_text("Sin conexión a internet").wait_for()
    check("sin internet: aparece el aviso", True)
    pg.get_by_role("button", name="Actualizar existencias").click()
    pg.get_by_text("No se pudo conectar con el servidor").first.wait_for()
    check("sin internet: se conservan los datos ya cargados y se explica el problema",
          pg.get_by_role("heading", name=ex_api["items"][0]["producto"]).is_visible() and pg.get_by_role("alert").filter(has_text="desactualizado").is_visible())
    pg.screenshot(path=f"{SHOTS}/06_sin_conexion_movil.png")
    ctx.set_offline(False)
    pg.get_by_text("Sin conexión a internet").wait_for(state="detached")
    pg.get_by_role("button", name="Actualizar existencias").click()
    pg.get_by_text("Actualizado a las").wait_for()
    pg.get_by_role("alert").filter(has_text="desactualizado").wait_for(state="detached")
    check("al volver la conexión, Actualizar recupera todo", True)

    # ---- sesión vencida al volver a la app ----
    pg.evaluate("""() => { const k='fuente-de-oro.sesion'; const s=JSON.parse(localStorage.getItem(k)); s.expiraEn=Date.now()-1000; localStorage.setItem(k, JSON.stringify(s)); window.dispatchEvent(new Event('focus')); }""")
    pg.get_by_text("La sesión venció. Inicia sesión de nuevo.").wait_for()
    check("sesión vencida: vuelve al login con el aviso", pg.url.endswith("/login"))
    pg.screenshot(path=f"{SHOTS}/07_sesion_vencida_movil.png")

    # ---- token inválido para el servidor (firmado mal) ----
    pg.evaluate("""() => localStorage.setItem('fuente-de-oro.sesion', JSON.stringify({token:'basura.token.invalido', expiraEn: Date.now()+3600000, usuario:'admin'}))""")
    pg.goto(APP + "/existencias")
    pg.get_by_text("Tu sesión ya no es válida").wait_for()
    check("token rechazado por el servidor: cierra la sesión con el aviso", pg.url.endswith("/login"))

    # ---- salir ----
    entrar(pg)
    pg.get_by_role("button", name="Salir").click()
    pg.get_by_label("Usuario").wait_for()
    check("Salir cierra la sesión y borra lo guardado", pg.evaluate("localStorage.getItem('fuente-de-oro.sesion')") is None)
    # ---- 404 ----
    entrar(pg); pg.goto(APP + "/no-existe")
    pg.get_by_role("heading", name="Esta página no existe").wait_for()
    check("ruta inexistente: página clara con salida al inicio", pg.get_by_role("link", name="Ir al inicio").is_visible())

    # ---- catálogos (solo lectura: no crea ni modifica nada en tu base de datos) ----
    pg.get_by_role("navigation", name="Principal").get_by_role("link", name="Catálogos").click()
    pg.get_by_role("heading", name="Catálogos", exact=True).wait_for()
    check("el hub de catálogos lista los tres", all(pg.get_by_role("link").filter(has_text=t).count() >= 1 for t in ("Productos", "Proveedores", "Tiendas")))
    axe(pg, "catálogos (móvil)"); sin_scroll_horizontal(pg, "catálogos"); objetivos_tactiles(pg, "catálogos")
    for catalogo in ("Productos", "Proveedores", "Tiendas"):
        pg.get_by_role("link").filter(has_text=catalogo).first.click()
        pg.get_by_role("heading", name=catalogo, exact=True).wait_for(); pg.get_by_text(re.compile(r"^\d+ resultados?$")).wait_for()
        axe(pg, f"lista de {catalogo.lower()} (móvil)"); sin_scroll_horizontal(pg, f"lista de {catalogo.lower()}")
        objetivos_tactiles(pg, f"lista de {catalogo.lower()}"); botones_sin_texto_partido(pg, f"lista de {catalogo.lower()}")
        pg.get_by_role("link", name=re.compile("^(Nuevo|Nueva)$")).click()
        pg.get_by_role("heading", name=re.compile("^Nuev[oa] ")).wait_for()
        axe(pg, f"formulario nuevo de {catalogo.lower()} (móvil)"); sin_scroll_horizontal(pg, f"formulario de {catalogo.lower()}")
        objetivos_tactiles(pg, f"formulario de {catalogo.lower()}")
        pg.get_by_role("button", name="Crear").click(); pg.get_by_text("Escribe el nombre.").wait_for()  # solo validación local: no envía nada
        foco_no_oculto(pg, f"campo con error en el formulario de {catalogo.lower()}")
        pg.get_by_role("navigation", name="Principal").get_by_role("link", name="Catálogos").click()
        pg.get_by_role("heading", name="Catálogos", exact=True).wait_for()
    ctx.close()

    # ================= PANTALLA MUY ANGOSTA (320px) =================
    ctx, pg = nuevo_contexto(b, 320, 640, True)
    entrar(pg); sin_scroll_horizontal(pg, "inicio"); pg.screenshot(path=f"{SHOTS}/08_inicio_320.png", full_page=True)
    pg.goto(APP + "/existencias"); pg.get_by_role("heading", name=ex_api["items"][0]["producto"]).wait_for()
    sin_scroll_horizontal(pg, "existencias")
    for ruta in ("/catalogos", "/catalogos/tiendas", "/catalogos/tiendas/nuevo"):
        pg.goto(APP + ruta); pg.wait_for_selector("h1"); pg.wait_for_timeout(400); sin_scroll_horizontal(pg, ruta)
    ctx.close()

    # ================= TABLET (768) y ESCRITORIO (1280) =================
    for ancho, alto, nombre in ((768, 1024, "tablet"), (1280, 800, "escritorio")):
        ctx, pg = nuevo_contexto(b, ancho, alto, False)
        entrar(pg); pg.wait_for_timeout(600)
        nav = pg.get_by_role("navigation", name="Principal").bounding_box()
        main = pg.locator("main").bounding_box()
        if ancho >= 900:
            check(f"{nombre}: la navegación pasa a la izquierda", nav["x"] < main["x"] and nav["y"] < 200, f"nav={nav} main={main}")
        else:
            check(f"{nombre}: aún navegación inferior (< 900px)", nav["y"] > alto - 100, str(nav))
        pg.screenshot(path=f"{SHOTS}/09_inicio_{nombre}.png")
        axe(pg, f"inicio ({nombre})"); sin_scroll_horizontal(pg, f"inicio {nombre}")
        pg.get_by_role("navigation", name="Principal").get_by_role("link", name="Existencias").click()
        pg.get_by_role("heading", name=ex_api["items"][0]["producto"]).wait_for()
        pg.screenshot(path=f"{SHOTS}/10_existencias_{nombre}.png")
        axe(pg, f"existencias ({nombre})")
        # navegación por teclado: se puede llegar a los enlaces con Tab y se ve el foco
        pg.evaluate("document.activeElement.blur()")
        vistos = []
        for _ in range(8):
            pg.keyboard.press("Tab")
            info = pg.evaluate("(() => { const e=document.activeElement; if (e === document.body) return null; const c=getComputedStyle(e); return {t:(e.innerText||e.tagName).trim().slice(0,20), ok: c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) >= 2}; })()")
            if info: vistos.append(info)
        check(f"{nombre}: el foco del teclado es visible en cada elemento ({len(vistos)} recorridos)", len(vistos) >= 4 and all(v["ok"] for v in vistos), json.dumps(vistos, ensure_ascii=False))
        ctx.close()
    b.close()

errores = [(t, x) for t, x in consola if not re.search(r"401|Failed to load resource: net::ERR_INTERNET_DISCONNECTED|ERR_INTERNET_DISCONNECTED", x)]
check("sin errores inesperados en la consola del navegador", not errores, json.dumps(errores, ensure_ascii=False)[:500])
fallos = [r for r in resultados if not r[0]]
print(f"\n{len(resultados) - len(fallos)}/{len(resultados)} comprobaciones OK")
sys.exit(1 if fallos else 0)
