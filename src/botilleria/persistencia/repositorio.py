"""Contrato de los repositorios: el controlador no sabe dónde viven los datos.

RepositorioCSV guarda en archivos y RepositorioMySQL guarda en la base de datos.
Los dos cumplen este mismo contrato (polimorfismo), así que el controlador
trabaja igual con cualquiera de ellos.
"""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from contextlib import contextmanager

from botilleria.modelo.cliente import Cliente
from botilleria.modelo.pago import ResultadoPago
from botilleria.modelo.pedido import Pedido
from botilleria.modelo.producto import Producto


class Repositorio(ABC):
    @property
    @abstractmethod
    def nombre(self) -> str:
        """Nombre corto del origen de los datos, por ejemplo 'Archivos CSV'."""

    @property
    def descripcion(self) -> str:
        """Texto para la barra de estado de la ventana."""
        return self.nombre

    @property
    @abstractmethod
    def destino(self) -> str:
        """Dónde quedan guardados los cambios, escrito para una frase."""

    @abstractmethod
    def cargar_productos(self) -> list[Producto]: ...

    @abstractmethod
    def cargar_clientes(self) -> list[Cliente]: ...

    @abstractmethod
    def guardar_productos(self, productos: Iterable[Producto]) -> None: ...

    @abstractmethod
    def guardar_clientes(self, clientes: Iterable[Cliente]) -> None: ...

    # Lo siguiente solo lo usan los repositorios que guardan pedidos (MySQL).
    # Por defecto no hacen nada, así RepositorioCSV queda igual que antes.

    def cargar_pedidos(self) -> list[Pedido]:
        return []

    def guardar_pedido(self, pedido: Pedido) -> None:
        return None

    def guardar_pago(self, pedido: Pedido, resultado: ResultadoPago, extra: dict) -> None:
        return None

    def eliminar_cliente(self, cliente_id: str) -> None:
        return None

    @contextmanager
    def transaccion(self):
        """Agrupa varios guardados: o quedan todos, o no queda ninguno."""
        yield

    def cerrar(self) -> None:
        return None
