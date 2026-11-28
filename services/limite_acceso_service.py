"""Cuota por operador autenticado, independiente de IP y establecimiento."""
from collections import deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException


class LimiteAcceso:
    def __init__(self, limite=10, ventana=60, max_operadores=10000, reloj=monotonic):
        self.limite = limite
        self.ventana = ventana
        self.max_operadores = max_operadores
        self.reloj = reloj
        self._intentos = {}
        self._lock = Lock()

    def consumir(self, id_operador: int) -> None:
        with self._lock:
            ahora = self.reloj()
            corte = ahora - self.ventana
            cola = self._intentos.get(id_operador)
            if cola is None:
                if len(self._intentos) >= self.max_operadores:
                    for clave, historial in list(self._intentos.items()):
                        if historial[-1] <= corte:
                            del self._intentos[clave]
                if len(self._intentos) >= self.max_operadores:
                    self._rechazar(self.ventana)
                cola = self._intentos[id_operador] = deque()
            while cola and cola[0] <= corte:
                cola.popleft()
            if len(cola) >= self.limite:
                self._rechazar(ceil(cola[0] + self.ventana - ahora))
            cola.append(ahora)

    @staticmethod
    def _rechazar(segundos):
        raise HTTPException(429, 'Demasiados intentos de verificacion',
                            headers={'Retry-After': str(max(1, segundos))})

    def reiniciar(self):
        with self._lock:
            self._intentos.clear()


limite_acceso = LimiteAcceso()
