"""Pruebas de config/database.json y de los mensajes de error. No necesitan MySQL.

Se ejecutan desde la carpeta que contiene src:

    PYTHONPATH=src python -m unittest discover -s tests
"""

import json
import tempfile
import unittest
from pathlib import Path

from botilleria.modelo.errores import PersistenciaError
from botilleria.persistencia.conexion_mysql import ConfiguracionMySQL, traducir_error


class PruebasConfiguracion(unittest.TestCase):
    def setUp(self):
        self._carpeta = tempfile.TemporaryDirectory()
        self.ruta = Path(self._carpeta.name) / "database.json"

    def tearDown(self):
        self._carpeta.cleanup()

    def test_sin_archivo_usa_los_valores_de_xampp(self):
        configuracion = ConfiguracionMySQL.cargar(self.ruta)
        self.assertEqual(
            (configuracion.host, configuracion.port, configuracion.user, configuracion.password),
            ("127.0.0.1", 3306, "root", ""),
        )
        self.assertEqual(configuracion.database, "botilleria")

    def test_guardar_y_volver_a_leer(self):
        original = ConfiguracionMySQL(user="axel", password="clave", database="otra")
        original.guardar(self.ruta)
        self.assertEqual(ConfiguracionMySQL.cargar(self.ruta), original)

    def test_las_claves_que_faltan_toman_su_valor_por_defecto(self):
        self.ruta.write_text(json.dumps({"host": "localhost", "port": "3307"}), encoding="utf-8")
        configuracion = ConfiguracionMySQL.cargar(self.ruta)
        self.assertEqual((configuracion.host, configuracion.port), ("localhost", 3307))
        self.assertEqual(configuracion.database, "botilleria")

    def test_datos_invalidos_dan_un_mensaje_claro(self):
        casos = {
            "{ no es json": "JSON válido",
            '{"port": 0}': "puerto",
            '{"host": " "}': "host",
            '{"user": ""}': "usuario",
            '{"database": ""}': "base de datos",
        }
        for texto, esperado in casos.items():
            with self.subTest(texto=texto):
                self.ruta.write_text(texto, encoding="utf-8")
                with self.assertRaises(PersistenciaError) as contexto:
                    ConfiguracionMySQL.cargar(self.ruta)
                self.assertIn(esperado, str(contexto.exception))

    def test_los_errores_de_mysql_se_explican(self):
        class ErrorFalso(Exception):
            def __init__(self, errno, msg=""):
                super().__init__(msg)
                self.errno, self.msg = errno, msg

        configuracion = ConfiguracionMySQL()
        casos = {2003: "XAMPP", 1045: "contraseña", 1049: "botilleria-database.sql"}
        for codigo, esperado in casos.items():
            with self.subTest(codigo=codigo):
                self.assertIn(esperado, traducir_error(ErrorFalso(codigo), configuracion))


if __name__ == "__main__":
    unittest.main()
