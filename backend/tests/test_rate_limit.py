from app.rate_limit import LoginRateLimiter


def test_bloquea_al_llegar_al_maximo_y_libera_al_pasar_el_tiempo():
    t = [0.0]
    limiter = LoginRateLimiter(max_fallos=3, bloqueo_segundos=60, reloj=lambda: t[0])
    limiter.registrar_fallo("k")
    limiter.registrar_fallo("k")
    assert limiter.segundos_restantes("k") == 0
    limiter.registrar_fallo("k")
    assert 0 < limiter.segundos_restantes("k") <= 61
    t[0] = 61.0
    assert limiter.segundos_restantes("k") == 0


def test_los_fallos_viejos_no_cuentan():
    t = [0.0]
    limiter = LoginRateLimiter(max_fallos=3, bloqueo_segundos=60, reloj=lambda: t[0])
    limiter.registrar_fallo("k")
    limiter.registrar_fallo("k")
    t[0] = 120.0  # los dos primeros ya salieron de la ventana
    limiter.registrar_fallo("k")
    assert limiter.segundos_restantes("k") == 0


def test_claves_independientes_y_reinicio():
    limiter = LoginRateLimiter(max_fallos=1, bloqueo_segundos=60)
    limiter.registrar_fallo("a")
    assert limiter.segundos_restantes("a") > 0
    assert limiter.segundos_restantes("b") == 0
    limiter.reiniciar("a")
    assert limiter.segundos_restantes("a") == 0
