"""Pruebas de regresión para la carga CSV y el ciclo de una venta (v2.1).

En la v2.1 la lectura de los CSV se reparte entre el repositorio (que traduce
las filas a objetos) y el modelo (que aplica las reglas del negocio), así que
las validaciones que antes hacía `RepositorioCSV` ahora viven en `Bodega`.
"""
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from botilleria.controladores import crear_controlador
from botilleria.modelo.bodega import Bodega
from botilleria.modelo.errores import PersistenciaError, ReglaNegocioError
from botilleria.persistencia import RepositorioCSV


CLIENTES_OK = (
    "id,nombre,telefono,direccion,es_vip,compras,total_comprado\n"
    "C001,Cliente Ejemplo,+56912345678,Calle 1,no,0,0\n"
)
PRODUCTOS_OK = (
    "id,tipo,nombre,precio,stock,mililitros,categoria\n"
    "P001,bebida,Bebida de prueba,1000,5,350,\n"
)


class PersistenciaCSVTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.directorio = Path(self.temporal.name)
        (self.directorio / "clientes.csv").write_text(CLIENTES_OK, encoding="utf-8")
        (self.directorio / "productos.csv").write_text(PRODUCTOS_OK, encoding="utf-8")
        self.repositorio = RepositorioCSV(self.directorio)

    def tearDown(self):
        self.temporal.cleanup()

    def test_rechaza_identificadores_duplicados_en_productos(self):
        """El repositorio avisa con el archivo y la fila, y la ventana muestra ese aviso."""
        (self.directorio / "productos.csv").write_text(
            PRODUCTOS_OK + "P001,snack,Otro,500,2,,Salado\n", encoding="utf-8"
        )
        with self.assertRaisesRegex(
            PersistenciaError, "fila 3.*identificador repetido.*P001"
        ):
            self.repositorio.cargar_productos()

    def test_el_modelo_tambien_rechaza_identificadores_duplicados(self):
        """Segunda barrera: `Bodega` no acepta dos productos con el mismo id."""
        producto = self.repositorio.cargar_productos()[0]
        with self.assertRaisesRegex(ReglaNegocioError, "Producto repetido: P001"):
            Bodega([producto, producto])

    def test_la_carga_ignora_las_columnas_sobrantes(self):
        """La v2.1 tolera columnas de más en el CSV: lee las que conoce y sigue."""
        (self.directorio / "productos.csv").write_text(
            PRODUCTOS_OK + "P002,snack,Extra,500,2,,Salado,inesperado\n",
            encoding="utf-8",
        )
        productos = self.repositorio.cargar_productos()
        self.assertEqual([p.id for p in productos], ["P001", "P002"])
        self.assertEqual(productos[1].nombre, "Extra")

    def test_un_cliente_repetido_se_conserva_una_sola_vez(self):
        """La v2.1 arma el catálogo de clientes por identificador: el repetido se pisa."""
        (self.directorio / "clientes.csv").write_text(
            CLIENTES_OK + "C001,Otro Cliente,+56912345679,Calle 2,si,0,0\n",
            encoding="utf-8",
        )
        controlador = crear_controlador(self.directorio, guardar=False)
        self.assertEqual(len(controlador.listar_clientes()), 1)
        self.assertEqual(controlador.obtener_cliente("C001").nombre, "Otro Cliente")

    def test_pagar_y_cancelar_actualiza_y_restituye_stock(self):
        controlador = crear_controlador(self.directorio, guardar=False)
        cliente = controlador.listar_clientes()[0]
        pedido = controlador.crear_pedido(cliente.id)
        controlador.agregar_producto(pedido.id, "P001", "2")

        resultado = controlador.pagar(pedido.id, "Tarjeta", False, "", "")
        self.assertTrue(resultado.aprobado)
        self.assertEqual(controlador.obtener_producto("P001").stock, 3)

        controlador.cancelar(pedido.id)
        self.assertEqual(controlador.obtener_producto("P001").stock, 5)
        self.assertTrue(pedido.stock_restituido)


if __name__ == "__main__":
    unittest.main()
