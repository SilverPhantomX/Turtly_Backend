from dataclasses import dataclass
from threading import Lock
from time import monotonic
from math import ceil


@dataclass(frozen=True)
class ResultadoLimite:

    permitido: bool
    limite: int
    restantes: int
    reintentar_en: int


class RateLimiter:

    def __init__(
        self,
        max_claves: int = 100000,
        reloj=monotonic
    ):

        self.contadores = {}

        self.lock = Lock()

        self.max_claves = max_claves

        self.reloj = reloj

        self.ultima_limpieza = self.reloj()


    def limpiar_expirados(self, ahora):

        expirados = [
            clave
            for clave, registro
            in self.contadores.items()
            if registro[1] <= ahora
        ]

        for clave in expirados:

            del self.contadores[clave]

        self.ultima_limpieza = ahora


    def comprobar(
        self,
        clave: str,
        limite: int,
        segundos: int
    ) -> ResultadoLimite:

        if limite <= 0 or segundos <= 0:

            raise ValueError(
                "Configuracion de limite invalida"
            )

        with self.lock:

            ahora = self.reloj()

            if ahora - self.ultima_limpieza >= 60:

                self.limpiar_expirados(ahora)

            registro = self.contadores.get(clave)

            if registro is None or registro[1] <= ahora:

                if (
                    clave not in self.contadores
                    and len(self.contadores) >= self.max_claves
                ):

                    self.limpiar_expirados(ahora)

                    if len(self.contadores) >= self.max_claves:

                        return ResultadoLimite(
                            permitido=False,
                            limite=limite,
                            restantes=0,
                            reintentar_en=60
                        )

                cantidad = 0

                expiracion = ahora + segundos

            else:

                cantidad, expiracion = registro

            espera = max(
                1,
                ceil(expiracion - ahora)
            )

            if cantidad >= limite:

                return ResultadoLimite(
                    permitido=False,
                    limite=limite,
                    restantes=0,
                    reintentar_en=espera
                )

            cantidad += 1

            self.contadores[clave] = (
                cantidad,
                expiracion
            )

            return ResultadoLimite(
                permitido=True,
                limite=limite,
                restantes=max(0, limite - cantidad),
                reintentar_en=espera
            )


    def reiniciar(self):

        with self.lock:

            self.contadores.clear()

            self.ultima_limpieza = self.reloj()