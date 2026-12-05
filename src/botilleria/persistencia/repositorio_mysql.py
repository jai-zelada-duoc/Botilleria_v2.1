"""RepositorioMySQL: lee y guarda clientes, productos, pedidos y pagos en MySQL.

Las tablas son las de botilleria-database.sql. Los identificadores de la base son
números (INT AUTO_INCREMENT) y los del modelo son texto (P001, cli-0001, ped-0001),
así que el repositorio recuerda a qué número de la base corresponde cada objeto.

Solo se escribe lo que cambió desde la última lectura o guardado, de modo que lo que
alguien edite en phpMyAdmin mientras la aplicación está abierta no se pisa sin querer.
"""

from collections.abc import Iterable
from contextlib import contextmanager

from botilleria.modelo.cliente import Cliente
from botilleria.modelo.errores import PersistenciaError, ReglaNegocioError
from botilleria.modelo.pago import ResultadoPago
from botilleria.modelo.pedido import EstadoPedido, Pedido
from botilleria.modelo.producto import Bebida, Producto, Snack
from botilleria.persistencia.conexion_mysql import ConexionMySQL, ConfiguracionMySQL, ErrorMySQL
from botilleria.persistencia.repositorio import Repositorio

# Nombre del medio en el modelo → valor del ENUM de la tabla pagos.
MEDIO_A_BASE = {"Tarjeta": "Tarjeta", "Efectivo": "Efectivo", "Billetera digital": "Billetera"}
MEDIO_A_MODELO = {base: modelo for modelo, base in MEDIO_A_BASE.items()}


def id_producto(numero: int) -> str:
    return f"P{numero:03d}"


def id_cliente(numero: int) -> str:
    return f"cli-{numero:04d}"


def id_pedido(numero: int) -> str:
    return f"ped-{numero:04d}"


def _entero(valor, donde: str) -> int:
    """MySQL devuelve DECIMAL(10,2) como Decimal; el modelo trabaja con pesos enteros."""
    try:
        numero = int(valor)
    except (TypeError, ValueError) as error:
        raise PersistenciaError(f"{donde}: se esperaba un número y llegó {valor!r}") from error
    if numero != valor:
        raise PersistenciaError(f"{donde}: debe ser un número entero y llegó {valor}")
    return numero


def _inferir_vip(subtotal: int, descuento: int, cliente_vip: bool) -> bool:
    """La base no guarda si el pedido fue VIP, pero sí el descuento que se aplicó."""
    if subtotal >= 10:
        return descuento > 0
    return bool(cliente_vip)


class RepositorioMySQL(Repositorio):
    def __init__(self, conexion: ConexionMySQL):
        self._conexion = conexion
        self._nivel = 0
        self._ids: dict[str, dict[str, int]] = {"cliente": {}, "producto": {}, "pedido": {}}
        self._nuevos: list[tuple[str, str]] = []
        self._copias: dict[tuple[str, str], tuple] = {}
        self._copias_pendientes: dict[tuple[str, str], tuple] = {}

    @property
    def configuracion(self) -> ConfiguracionMySQL:
        return self._conexion.configuracion

    @property
    def nombre(self) -> str:
        return "MySQL"

    @property
    def descripcion(self) -> str:
        return f"MySQL · {self.configuracion.descripcion}"

    @property
    def destino(self) -> str:
        return "la base de datos MySQL"

    def cerrar(self) -> None:
        self._conexion.cerrar()

    # --- transacciones ---

    @contextmanager
    def transaccion(self):
        """Los guardados anidados comparten una sola transacción: se confirma al salir de la primera."""
        self._nivel += 1
        try:
            yield
        except BaseException:
            self._nivel -= 1
            if self._nivel == 0:
                self._revertir()
            raise
        self._nivel -= 1
        if self._nivel == 0:
            self._confirmar()

    def _confirmar(self) -> None:
        try:
            self._conexion.confirmar()
        except ErrorMySQL as error:
            self._revertir()
            raise self._conexion.traducir(error) from error
        self._copias.update(self._copias_pendientes)
        self._copias_pendientes.clear()
        self._nuevos.clear()

    def _revertir(self) -> None:
        try:
            self._conexion.revertir()
        except ErrorMySQL:
            pass  # si la conexión ya se perdió, MySQL descarta la transacción por su cuenta
        for tipo, identificador in self._nuevos:
            self._ids[tipo].pop(identificador, None)
        self._nuevos.clear()
        self._copias_pendientes.clear()

    # --- acceso a la base ---

    def _consultar(self, sql: str, parametros: tuple = ()) -> list[tuple]:
        cursor = self._conexion.cursor()
        try:
            cursor.execute(sql, parametros)
            return list(cursor.fetchall())
        except ErrorMySQL as error:
            raise self._conexion.traducir(error) from error
        finally:
            cursor.close()

    def _ejecutar(self, sql: str, parametros: tuple = ()) -> int | None:
        """Ejecuta una escritura. Devuelve el id que la base asignó, si fue un INSERT."""
        cursor = self._conexion.cursor()
        try:
            cursor.execute(sql, parametros)
            return cursor.lastrowid
        except ErrorMySQL as error:
            raise self._conexion.traducir(error) from error
        finally:
            cursor.close()

    def _recordar_id(self, tipo: str, identificador: str, numero: int) -> None:
        self._ids[tipo][identificador] = numero
        self._nuevos.append((tipo, identificador))

    def _cambio(self, tipo: str, identificador: str, valores: tuple) -> bool:
        """True si el objeto cambió desde la última vez que se leyó o guardó."""
        clave = (tipo, identificador)
        anterior = self._copias_pendientes.get(clave, self._copias.get(clave))
        if anterior == valores:
            return False
        self._copias_pendientes[clave] = valores
        return True

    # --- lectura ---

    def cargar_productos(self) -> list[Producto]:
        with self.transaccion():
            filas = self._consultar(
                "SELECT p.id_producto, p.nombre, p.precio, p.stock, p.tipo, b.mililitros, s.categoria "
                "FROM productos p "
                "LEFT JOIN bebidas b ON b.id_producto = p.id_producto "
                "LEFT JOIN snacks s ON s.id_producto = p.id_producto "
                "ORDER BY p.id_producto"
            )
        self._ids["producto"] = {}
        productos = []
        for numero, nombre, precio, stock, tipo, mililitros, categoria in filas:
            donde = f"Producto {numero} de la base de datos"
            identificador = id_producto(numero)
            base = (identificador, nombre, _entero(precio, donde), _entero(stock, donde))
            try:
                if tipo == "Bebida":
                    if mililitros is None:
                        raise PersistenciaError(f"{donde}: es una bebida pero no tiene fila en la tabla bebidas")
                    producto: Producto = Bebida(*base, _entero(mililitros, donde))
                elif tipo == "Snack":
                    if categoria is None:
                        raise PersistenciaError(f"{donde}: es un snack pero no tiene fila en la tabla snacks")
                    producto = Snack(*base, categoria)
                else:
                    raise PersistenciaError(f"{donde}: tipo desconocido {tipo!r}")
            except ReglaNegocioError as error:
                raise PersistenciaError(f"{donde}: {error}") from error
            self._ids["producto"][identificador] = numero
            self._copias[("producto", identificador)] = self._valores_producto(producto)
            productos.append(producto)
        return productos

    def cargar_clientes(self) -> list[Cliente]:
        with self.transaccion():
            filas = self._consultar(
                "SELECT id_cliente, nombre, telefono, direccion, es_vip, compras, total_comprado "
                "FROM clientes ORDER BY id_cliente"
            )
        self._ids["cliente"] = {}
        clientes = []
        for numero, nombre, telefono, direccion, es_vip, compras, total in filas:
            donde = f"Cliente {numero} de la base de datos"
            identificador = id_cliente(numero)
            try:
                cliente = Cliente(
                    identificador,
                    nombre,
                    telefono,
                    direccion,
                    bool(es_vip),
                    _entero(compras, donde),
                    _entero(total, donde),
                )
            except ReglaNegocioError as error:
                raise PersistenciaError(f"{donde}: {error}") from error
            self._ids["cliente"][identificador] = numero
            self._copias[("cliente", identificador)] = self._valores_cliente(cliente)
            clientes.append(cliente)
        return clientes

    def cargar_pedidos(self) -> list[Pedido]:
        with self.transaccion():
            pedidos_bd = self._consultar(
                "SELECT p.id_pedido, p.id_cliente, p.estado, p.descuento, c.es_vip "
                "FROM pedidos p JOIN clientes c ON c.id_cliente = p.id_cliente "
                "ORDER BY p.id_pedido"
            )
            lineas_bd = self._consultar(
                "SELECT d.id_pedido, d.id_producto, pr.nombre, d.precio_unitario, d.cantidad "
                "FROM detalles_pedidos d JOIN productos pr ON pr.id_producto = d.id_producto "
                "ORDER BY d.id_pedido, d.id_detalle"
            )
            pagos_bd = self._consultar(
                "SELECT id_pedido, metodo_pago, referencia FROM pagos "
                "WHERE estado = 'Completado' ORDER BY id_pago"
            )
        lineas: dict[int, list[dict]] = {}
        for numero, producto, nombre, precio, cantidad in lineas_bd:
            donde = f"Detalle del pedido {numero} de la base de datos"
            lineas.setdefault(numero, []).append(
                {
                    "producto_id": id_producto(producto),
                    "nombre": nombre,
                    "precio_unitario": _entero(precio, donde),
                    "cantidad": _entero(cantidad, donde),
                }
            )
        pagos = {numero: (medio, referencia) for numero, medio, referencia in pagos_bd}
        estados = {estado.etiqueta: estado for estado in EstadoPedido}

        self._ids["pedido"] = {}
        pedidos = []
        for numero, cliente, estado_texto, descuento, cliente_vip in pedidos_bd:
            donde = f"Pedido {numero} de la base de datos"
            estado = estados.get(estado_texto or "Creado")
            if estado is None:
                raise PersistenciaError(f"{donde}: estado desconocido {estado_texto!r}")
            detalles = lineas.get(numero, [])
            subtotal = sum(d["precio_unitario"] * d["cantidad"] for d in detalles)
            pago = pagos.get(numero) if estado is not EstadoPedido.CREADO else None
            if estado is EstadoPedido.PAGADO and pago is None:
                raise PersistenciaError(f"{donde}: está Pagado pero no tiene un pago Completado en la tabla pagos")
            historial = [EstadoPedido.CREADO]
            if estado is EstadoPedido.PAGADO or (estado is EstadoPedido.CANCELADO and pago):
                historial.append(EstadoPedido.PAGADO)
            if estado is EstadoPedido.CANCELADO:
                historial.append(EstadoPedido.CANCELADO)
            datos = {
                "id": id_pedido(numero),
                "cliente_id": id_cliente(cliente),
                "es_vip": _inferir_vip(subtotal, _entero(descuento, donde), cliente_vip),
                "estado": estado.value,
                "historial": [e.value for e in historial],
                "stock_descontado": pago is not None,
                "stock_restituido": estado is EstadoPedido.CANCELADO and pago is not None,
                "pago": None
                if pago is None
                else {
                    "aprobado": True,
                    "referencia": pago[1] or "",
                    "medio": MEDIO_A_MODELO.get(pago[0], pago[0]),
                    "mensaje": "Pago aprobado (leído de la base de datos)",
                },
                "detalles": detalles,
            }
            try:
                pedido = Pedido.desde_diccionario(datos)
            except ReglaNegocioError as error:
                raise PersistenciaError(f"{donde}: {error}") from error
            self._ids["pedido"][pedido.id] = numero
            self._copias[("pedido", pedido.id)] = self._valores_pedido(pedido)
            pedidos.append(pedido)
        return pedidos

    # --- escritura ---

    @staticmethod
    def _valores_producto(producto: Producto) -> tuple:
        extra = producto.mililitros if isinstance(producto, Bebida) else producto.categoria
        return (producto.nombre, producto.precio, producto.stock, extra)

    @staticmethod
    def _valores_cliente(cliente: Cliente) -> tuple:
        return (
            cliente.nombre,
            cliente.telefono,
            cliente.direccion,
            cliente.es_vip,
            cliente.compras,
            cliente.total_comprado,
        )

    @staticmethod
    def _valores_pedido(pedido: Pedido) -> tuple:
        lineas = tuple((d.producto_id, d.cantidad, d.precio_unitario) for d in pedido.detalles)
        return (pedido.estado.value, pedido.subtotal, pedido.descuento, pedido.total, lineas)

    def guardar_productos(self, productos: Iterable[Producto]) -> None:
        with self.transaccion():
            for producto in productos:
                valores = self._valores_producto(producto)
                if not self._cambio("producto", producto.id, valores):
                    continue
                nombre, precio, stock, extra = valores
                numero = self._ids["producto"].get(producto.id)
                if numero is None:
                    numero = self._ejecutar(
                        "INSERT INTO productos (nombre, precio, stock, tipo) VALUES (%s, %s, %s, %s)",
                        (nombre, precio, stock, producto.tipo_visible),
                    )
                    self._recordar_id("producto", producto.id, numero)
                    if isinstance(producto, Bebida):
                        self._ejecutar(
                            "INSERT INTO bebidas (id_producto, mililitros) VALUES (%s, %s)", (numero, extra)
                        )
                    else:
                        self._ejecutar(
                            "INSERT INTO snacks (id_producto, categoria) VALUES (%s, %s)", (numero, extra)
                        )
                else:
                    self._ejecutar(
                        "UPDATE productos SET nombre = %s, precio = %s, stock = %s WHERE id_producto = %s",
                        (nombre, precio, stock, numero),
                    )
                    if isinstance(producto, Bebida):
                        self._ejecutar(
                            "UPDATE bebidas SET mililitros = %s WHERE id_producto = %s", (extra, numero)
                        )
                    else:
                        self._ejecutar(
                            "UPDATE snacks SET categoria = %s WHERE id_producto = %s", (extra, numero)
                        )

    def guardar_clientes(self, clientes: Iterable[Cliente]) -> None:
        with self.transaccion():
            for cliente in clientes:
                valores = self._valores_cliente(cliente)
                if not self._cambio("cliente", cliente.id, valores):
                    continue
                nombre, telefono, direccion, es_vip, compras, total = valores
                numero = self._ids["cliente"].get(cliente.id)
                if numero is None:
                    numero = self._ejecutar(
                        "INSERT INTO clientes (nombre, telefono, direccion, es_vip, compras, total_comprado) "
                        "VALUES (%s, %s, %s, %s, %s, %s)",
                        (nombre, telefono, direccion, int(es_vip), compras, total),
                    )
                    self._recordar_id("cliente", cliente.id, numero)
                else:
                    self._ejecutar(
                        "UPDATE clientes SET nombre = %s, telefono = %s, direccion = %s, es_vip = %s, "
                        "compras = %s, total_comprado = %s WHERE id_cliente = %s",
                        (nombre, telefono, direccion, int(es_vip), compras, total, numero),
                    )

    def eliminar_cliente(self, cliente_id: str) -> None:
        numero = self._ids["cliente"].get(cliente_id)
        if numero is None:
            return  # nunca llegó a la base
        with self.transaccion():
            self._ejecutar("DELETE FROM clientes WHERE id_cliente = %s", (numero,))

    def guardar_pedido(self, pedido: Pedido) -> None:
        with self.transaccion():
            valores = self._valores_pedido(pedido)
            if not self._cambio("pedido", pedido.id, valores):
                return
            cliente = self._ids["cliente"].get(pedido.cliente_id)
            if cliente is None:
                raise PersistenciaError("El cliente de este pedido todavía no está guardado en la base de datos")
            numero = self._ids["pedido"].get(pedido.id)
            if numero is None:
                numero = self._ejecutar(
                    "INSERT INTO pedidos (id_cliente, estado, subtotal, descuento, total) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (cliente, pedido.estado.etiqueta, pedido.subtotal, pedido.descuento, pedido.total),
                )
                self._recordar_id("pedido", pedido.id, numero)
            else:
                self._ejecutar(
                    "UPDATE pedidos SET estado = %s, subtotal = %s, descuento = %s, total = %s "
                    "WHERE id_pedido = %s",
                    (pedido.estado.etiqueta, pedido.subtotal, pedido.descuento, pedido.total, numero),
                )
            self._ejecutar("DELETE FROM detalles_pedidos WHERE id_pedido = %s", (numero,))
            for detalle in pedido.detalles:
                producto = self._ids["producto"].get(detalle.producto_id)
                if producto is None:
                    raise PersistenciaError(f"El producto {detalle.nombre} todavía no está guardado en la base de datos")
                self._ejecutar(
                    "INSERT INTO detalles_pedidos (id_pedido, id_producto, cantidad, precio_unitario) "
                    "VALUES (%s, %s, %s, %s)",
                    (numero, producto, detalle.cantidad, detalle.precio_unitario),
                )

    def guardar_pago(self, pedido: Pedido, resultado: ResultadoPago, extra: dict) -> None:
        """Cada intento de cobro deja una fila en pagos: los rechazados quedan como 'Fallido'."""
        numero = self._ids["pedido"].get(pedido.id)
        if numero is None:
            raise PersistenciaError("El pedido todavía no está guardado en la base de datos")
        medio = MEDIO_A_BASE.get(resultado.medio)
        if medio is None:
            raise PersistenciaError(f"Medio de pago desconocido: {resultado.medio}")
        with self.transaccion():
            pago = self._ejecutar(
                "INSERT INTO pagos (id_pedido, metodo_pago, estado, referencia, monto) "
                "VALUES (%s, %s, %s, %s, %s)",
                (
                    numero,
                    medio,
                    "Completado" if resultado.aprobado else "Fallido",
                    resultado.referencia or None,
                    pedido.total,
                ),
            )
            if not resultado.aprobado:
                return
            if medio == "Tarjeta":
                self._ejecutar(
                    "INSERT INTO pagos_tarjeta (id_pago, codigo_autorizacion) VALUES (%s, %s)",
                    (pago, resultado.referencia),
                )
            elif medio == "Efectivo":
                self._ejecutar(
                    "INSERT INTO pagos_efectivo (id_pago, monto_recibido, cambio) VALUES (%s, %s, %s)",
                    (pago, extra["monto_recibido"], extra["cambio"]),
                )
            else:
                self._ejecutar(
                    "INSERT INTO pagos_billetera (id_pago, saldo_antes) VALUES (%s, %s)",
                    (pago, extra["saldo_antes"]),
                )
