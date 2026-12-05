"""Conexión a MySQL: aquí se importa la librería y se lee config/database.json.

Este es el archivo del proyecto que trae la librería de MySQL. Se instala una vez con:

    pip install mysql-connector-python

Si la librería no está instalada, la aplicación sigue funcionando con los CSV y
avisa qué falta cuando se intenta conectar.
"""

import json
from dataclasses import dataclass, replace
from pathlib import Path

from botilleria.modelo.errores import PersistenciaError
from botilleria.rutas import DATABASE_JSON

try:
    import mysql.connector
    from mysql.connector import Error as ErrorMySQL
except ImportError:  # la librería no está instalada
    mysql = None

    class ErrorMySQL(Exception):  # type: ignore[no-redef]
        """Marcador: sin la librería no existen errores de MySQL."""


MENSAJE_SIN_LIBRERIA = (
    "Falta la librería de MySQL para Python.\n\n"
    "Ábrela una vez en la terminal de VS Code y ejecuta:\n"
    "    pip install mysql-connector-python\n\n"
    "Luego cierra la aplicación y vuelve a abrirla."
)

# Tablas que crea botilleria-database.sql y que la aplicación necesita.
TABLAS = (
    "clientes",
    "productos",
    "bebidas",
    "snacks",
    "pedidos",
    "detalles_pedidos",
    "pagos",
    "pagos_tarjeta",
    "pagos_efectivo",
    "pagos_billetera",
)


@dataclass(frozen=True)
class ConfiguracionMySQL:
    """Datos para conectarse. Se leen y se guardan en config/database.json."""

    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "botilleria"
    charset: str = "utf8mb4"
    collation: str = "utf8mb4_general_ci"
    conectar_al_iniciar: bool = False

    @property
    def descripcion(self) -> str:
        return f"{self.database} en {self.host}:{self.port}"

    def validar(self) -> "ConfiguracionMySQL":
        """Devuelve la configuración con los textos limpios, o falla con un mensaje claro."""
        limpia = replace(
            self,
            host=str(self.host).strip(),
            user=str(self.user).strip(),
            database=str(self.database).strip(),
        )
        if not limpia.host:
            raise PersistenciaError("Escribe el host (por ejemplo 127.0.0.1 o localhost)")
        if type(limpia.port) is not int or not 1 <= limpia.port <= 65535:
            raise PersistenciaError("El puerto debe ser un número entre 1 y 65535 (MySQL usa 3306)")
        if not limpia.user:
            raise PersistenciaError("Escribe el usuario (en XAMPP es root)")
        if not limpia.database:
            raise PersistenciaError("Escribe el nombre de la base de datos (botilleria)")
        if type(limpia.conectar_al_iniciar) is not bool:
            raise PersistenciaError("conectar_al_iniciar debe ser true o false")
        return limpia

    def parametros(self) -> dict:
        """Argumentos para mysql.connector.connect().

        use_pure y collation evitan el error "Unknown collation: utf8mb4_0900_ai_ci"
        que algunas versiones del conector provocan contra MariaDB (el MySQL de XAMPP).
        """
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database,
            "charset": self.charset,
            "collation": self.collation,
            "use_pure": True,
            "connection_timeout": 5,
        }

    def a_diccionario(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database,
            "charset": self.charset,
            "collation": self.collation,
            "conectar_al_iniciar": self.conectar_al_iniciar,
        }

    @classmethod
    def desde_diccionario(cls, datos: dict) -> "ConfiguracionMySQL":
        """Las claves que falten toman su valor por defecto; las desconocidas se ignoran."""
        if not isinstance(datos, dict):
            raise PersistenciaError("database.json debe contener un objeto con la configuración")
        base = cls()

        def valor(clave: str):
            dato = datos.get(clave)
            return getattr(base, clave) if dato is None else dato

        try:
            puerto = valor("port")
            if isinstance(puerto, str) and puerto.strip().isdigit():
                puerto = int(puerto.strip())
            configuracion = cls(
                host=str(valor("host")),
                port=puerto,
                user=str(valor("user")),
                password=str(valor("password")),
                database=str(valor("database")),
                charset=str(valor("charset")),
                collation=str(valor("collation")),
                conectar_al_iniciar=valor("conectar_al_iniciar"),
            )
        except (TypeError, ValueError) as error:
            raise PersistenciaError(f"database.json tiene un valor inválido: {error}") from error
        return configuracion.validar()

    @classmethod
    def cargar(cls, ruta: Path | str = DATABASE_JSON) -> "ConfiguracionMySQL":
        """Lee el JSON. Si el archivo no existe, usa los valores por defecto de XAMPP."""
        ruta = Path(ruta)
        if not ruta.exists():
            return cls()
        try:
            with ruta.open("r", encoding="utf-8-sig") as archivo:
                datos = json.load(archivo)
        except json.JSONDecodeError as error:
            raise PersistenciaError(
                f"{ruta.name} no es un JSON válido (línea {error.lineno}): {error.msg}"
            ) from error
        except (OSError, UnicodeDecodeError) as error:
            raise PersistenciaError(f"No se pudo leer {ruta.name}: {error}") from error
        return cls.desde_diccionario(datos)

    def guardar(self, ruta: Path | str = DATABASE_JSON) -> None:
        ruta = Path(ruta)
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            with ruta.open("w", encoding="utf-8", newline="\n") as archivo:
                json.dump(self.a_diccionario(), archivo, indent=2, ensure_ascii=False)
                archivo.write("\n")
        except OSError as error:
            raise PersistenciaError(f"No se pudo guardar {ruta.name}: {error}") from error


def traducir_error(error: Exception, configuracion: ConfiguracionMySQL) -> str:
    """Convierte un error del conector en un mensaje que se entienda sin saber SQL."""
    codigo = getattr(error, "errno", None)
    texto = getattr(error, "msg", None) or str(error)
    if codigo in (2002, 2003):
        return (
            f"No se pudo conectar a {configuracion.host}:{configuracion.port}.\n"
            "¿Está iniciado MySQL? En XAMPP presiona Start en la fila de MySQL."
        )
    if codigo == 2005:
        return f"No se encontró el servidor '{configuracion.host}'. Revisa el host."
    if codigo in (2006, 2013, 2055):
        return (
            "Se perdió la conexión con MySQL.\n"
            "Vuelve a conectarte desde Configuración → Conexión a MySQL."
        )
    if codigo == 1045:
        return f"Usuario o contraseña incorrectos para '{configuracion.user}'."
    if codigo == 1049:
        return (
            f"La base de datos '{configuracion.database}' no existe.\n"
            "Impórtala en phpMyAdmin con el archivo botilleria-database.sql."
        )
    if codigo == 1044:
        return f"El usuario '{configuracion.user}' no tiene permiso sobre '{configuracion.database}'."
    if codigo in (1146, 1054):
        return (
            f"Las tablas de '{configuracion.database}' no coinciden con las que usa la aplicación "
            f"({texto}).\nVuelve a importar botilleria-database.sql."
        )
    if codigo == 1062:
        return "Ya existe un registro con ese valor en la base de datos (por ejemplo, un nombre de producto repetido)."
    if codigo in (1451, 1452):
        return "La operación se opone a datos relacionados en la base (por ejemplo, un cliente que tiene pedidos)."
    if codigo in (3819, 4025):
        return f"Un dato no cumple las reglas de la tabla ({texto})."
    if codigo in (1406, 1264):
        return f"Un dato es demasiado largo o grande para su columna ({texto})."
    if codigo == 1273:
        return (
            f"MySQL no reconoce la colación '{configuracion.collation}' ({texto}).\n"
            "Usa utf8mb4_general_ci en config/database.json."
        )
    if codigo is not None:
        return f"MySQL respondió con un error ({codigo}): {texto}"
    return f"Error de MySQL: {texto}"


class ConexionMySQL:
    """Una conexión abierta a la base. La usa RepositorioMySQL para leer y guardar."""

    def __init__(self, configuracion: ConfiguracionMySQL):
        self._configuracion = configuracion.validar()
        self._conexion = None

    @property
    def configuracion(self) -> ConfiguracionMySQL:
        return self._configuracion

    @property
    def abierta(self) -> bool:
        return self._conexion is not None

    @staticmethod
    def libreria_disponible() -> bool:
        return mysql is not None

    def abrir(self) -> None:
        if mysql is None:
            raise PersistenciaError(MENSAJE_SIN_LIBRERIA)
        self.cerrar()
        try:
            self._conexion = mysql.connector.connect(**self._configuracion.parametros())
        except ErrorMySQL as error:
            raise PersistenciaError(traducir_error(error, self._configuracion)) from error

    def traducir(self, error: Exception) -> PersistenciaError:
        return PersistenciaError(traducir_error(error, self._configuracion))

    def cursor(self):
        if self._conexion is None:
            raise PersistenciaError("No hay conexión abierta con MySQL")
        # buffered: trae todas las filas de una vez y evita el error "Unread result found".
        return self._conexion.cursor(buffered=True)

    def confirmar(self) -> None:
        if self._conexion is not None:
            self._conexion.commit()

    def revertir(self) -> None:
        if self._conexion is not None:
            self._conexion.rollback()

    def cerrar(self) -> None:
        if self._conexion is None:
            return
        try:
            self._conexion.close()
        except ErrorMySQL:
            pass
        finally:
            self._conexion = None

    @classmethod
    def probar(cls, configuracion: ConfiguracionMySQL) -> str:
        """Abre una conexión de prueba, revisa las tablas y la cierra. No cambia ningún dato."""
        conexion = cls(configuracion)
        conexion.abrir()
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT VERSION()")
            version = str(cursor.fetchall()[0][0])
            for tabla in TABLAS:
                cursor.execute(f"SELECT 1 FROM {tabla} LIMIT 1")
                cursor.fetchall()
            cursor.close()
        except ErrorMySQL as error:
            raise conexion.traducir(error) from error
        finally:
            conexion.cerrar()
        return f"Conexión correcta con '{conexion.configuracion.database}' (servidor {version})."
