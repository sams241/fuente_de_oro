"""Límite de intentos fallidos de login, en memoria.

Limitación conocida: se reinicia al reiniciar la API y no se comparte entre varios procesos.
Para un solo servidor es suficiente. La clave es "ip|usuario": así un atacante externo no bloquea
al administrador desde otra IP. Detrás de un proxy inverso, la IP será la del proxy hasta que se
configure el reenvío confiable de cabeceras (tema de la fase de despliegue).
"""
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

_MAX_ENTRADAS = 10_000


@dataclass
class _Entrada:
    fallos: list[float] = field(default_factory=list)
    bloqueado_hasta: float = 0.0


class LoginRateLimiter:
    def __init__(self, max_fallos: int, bloqueo_segundos: int, reloj: Callable[[], float] = time.monotonic):
        self._max = max_fallos
        self._bloqueo = bloqueo_segundos
        self._reloj = reloj
        self._entradas: dict[str, _Entrada] = {}
        self._lock = threading.Lock()

    def segundos_restantes(self, clave: str) -> int:
        """Segundos de bloqueo que quedan para esta clave (0 si no está bloqueada)."""
        with self._lock:
            entrada = self._entradas.get(clave)
            if not entrada:
                return 0
            restante = entrada.bloqueado_hasta - self._reloj()
            return int(restante) + 1 if restante > 0 else 0

    def registrar_fallo(self, clave: str) -> None:
        with self._lock:
            ahora = self._reloj()
            if len(self._entradas) > _MAX_ENTRADAS:
                self._purgar(ahora)
            entrada = self._entradas.setdefault(clave, _Entrada())
            entrada.fallos = [t for t in entrada.fallos if ahora - t < self._bloqueo]
            entrada.fallos.append(ahora)
            if len(entrada.fallos) >= self._max:
                entrada.bloqueado_hasta = ahora + self._bloqueo
                entrada.fallos.clear()

    def reiniciar(self, clave: str) -> None:
        with self._lock:
            self._entradas.pop(clave, None)

    def _purgar(self, ahora: float) -> None:
        vencidas = [
            k for k, e in self._entradas.items()
            if e.bloqueado_hasta <= ahora and all(ahora - t >= self._bloqueo for t in e.fallos)
        ]
        for k in vencidas:
            del self._entradas[k]
