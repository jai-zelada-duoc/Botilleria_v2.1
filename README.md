# Botillería — Área de ventas (Python) — Versión 2.1

Área de ventas de una botillería con POO, siguiendo la estructura de FlashFood. Es la conversión a Python de la v1.0 en Java. La v2.0 sumó la conexión a MySQL y la v2.1 la presenta como una ventana de Persistencia: se puede trabajar con los archivos CSV o con la base de datos, y cambiar mientras la aplicación está abierta.

## Ejecutar

Requiere Python 3.12 o superior con Tkinter. Desde la carpeta que contiene `src`:

```powershell
$env:PYTHONPATH="src"; python -m botilleria
```

En CMD: `set PYTHONPATH=src && python -m botilleria`. En Mac o Linux: `PYTHONPATH=src python3 -m botilleria`.

Se abre la ventana con el menú lateral. También funciona con **F5** en VS Code, abriendo la carpeta que contiene `src` y eligiendo "Botillería (ventana)".

La demostración sin ventanas se ejecuta con `python -m botilleria.demo` (con el mismo `PYTHONPATH`).

### Comprobar Tkinter

```bash
python -m tkinter
```

Debe abrir una ventanita de prueba. Si dice `No module named tkinter`:

- **Windows:** vuelve a ejecutar el instalador de Python, elige *Modify* y marca *tcl/tk and IDLE*.
- **Linux (Debian/Ubuntu):** `sudo apt install python3-tk`.
- **Mac:** instala Python desde python.org, o `brew install python-tk`.

### Primer uso

Al abrir, ya hay tres clientes de ejemplo y el catálogo de la bodega cargados desde `data/`:

1. **Clientes:** registra, edita o elimina. Los cambios se guardan solos en `clientes.csv` (o en MySQL, si estás conectado). No se puede eliminar un cliente con pedidos.
2. **Pedidos:** elige el cliente, crea el pedido y agrega productos.
3. **Pagos:** elige el pedido, el medio de pago y procésalo. Al aprobarse, se actualizan `productos.csv` y `clientes.csv`.
4. **Registro Voucher:** muestra la boleta del pedido pagado, terminada en **PAGADO!**.
5. **Productos:** la pestaña *Productos en bodega* muestra el stock y, con **Activar edición**, permite cambiar nombre, precio, stock y detalle. La pestaña *Agregar producto* crea productos nuevos (se guardan en `productos.csv` o en MySQL).
6. **Detalle del pedido** muestra las líneas y los totales.

## Conectar a MySQL (XAMPP)

La aplicación abre siempre con los archivos CSV y funciona sin MySQL. Para usar la base de datos:

1. **Instala la librería** (una sola vez, en la terminal de VS Code): `pip install mysql-connector-python`. También sirve `pip install -r requirements.txt`. Esa librería se importa en `src/botilleria/persistencia/conexion_mysql.py`.
2. **Abre XAMPP** y presiona **Start** en la fila de MySQL (Apache solo se necesita para phpMyAdmin).
3. **Crea la base**: en phpMyAdmin importa `database/botilleria-database.sql`. Crea la base `botilleria` con sus 10 tablas y datos de ejemplo. Si ya la importaste, no repitas este paso.
4. **Abre la aplicación** y entra a **Configuración → Persistencia y conexión a MySQL…** (o haz clic en la franja de abajo).
5. Elige **Base de datos MySQL**: se habilitan los campos de conexión, que vienen de `config/database.json`. Con XAMPP o MySQL local normalmente son: servidor `127.0.0.1`, puerto `3306`, usuario `root`, tu contraseña y base `botilleria`.
6. Presiona **Probar conexión**. Si dice "Conexión correcta", presiona **Guardar y aplicar**.

La franja inferior de la ventana muestra de dónde vienen los datos (`Archivos CSV` o `MySQL · botilleria en 127.0.0.1:3306`). Para volver a los archivos, elige **Archivos CSV (carpeta data/)** y presiona **Guardar y aplicar**; **Deshacer cambios** restaura lo último guardado. Lo que elijas queda en `database.json`: si dejas MySQL, la aplicación intentará conectarse al abrir y, si no puede, avisa y sigue con los CSV.

### Qué se guarda en MySQL

| En la aplicación | Tabla |
| --- | --- |
| Clientes (con compras y total comprado) | `clientes` |
| Productos | `productos` y, según el tipo, `bebidas` o `snacks` |
| Pedidos y sus líneas | `pedidos` y `detalles_pedidos` |
| Cada intento de pago (un rechazo queda como `Fallido`) | `pagos` y `pagos_tarjeta`, `pagos_efectivo` o `pagos_billetera` |

- Una venta guarda juntos el pedido, el pago, el stock y las compras del cliente: o quedan todos o no queda ninguno.
- Solo se escribe lo que cambió, así que lo que alguien edite en phpMyAdmin con la aplicación abierta no se pisa.
- Los pedidos y vouchers **sí** se conservan en MySQL: al volver a abrir y conectar siguen ahí.
- Los identificadores de la base son números; en pantalla se ven como `P001`, `cli-0001` y `ped-0001`.
- Si MySQL se apaga a mitad de la sesión, la aplicación avisa y ese cambio no queda guardado. Vuelve a conectar desde Configuración para recargar lo que hay en la base.
- `config/database.json` guarda la contraseña como texto. Si usas una contraseña real, no subas ese archivo a GitHub.

## Datos (carpeta `data/`)

| Archivo | Contenido | Uso |
| --- | --- | --- |
| `clientes.csv` | `id, nombre, telefono, direccion, es_vip, compras, total_comprado` (`es_vip`: `si` o `no`) | Se lee al abrir; se guarda al registrar, editar, eliminar, vender o cancelar |
| `productos.csv` | `id, tipo, nombre, precio, stock, mililitros, categoria` | Se lee al abrir; se guarda al vender, cancelar o editar un producto |

En `productos.csv`, `tipo` es `bebida` (usa `mililitros`) o `snack` (usa `categoria`). Para agregar un producto usa la pestaña *Agregar producto*, y para cambiar uno existente el botón de edición. Quitar productos solo se puede editando el archivo con el Bloc de notas y la aplicación cerrada. Si `compras` y `total_comprado` faltan en `clientes.csv`, se leen como 0. Si lo abres con Excel, ten cuidado con los teléfonos que empiezan con `+`.

Con los CSV, los pedidos y los vouchers no se guardan: el Registro Voucher muestra los pedidos pagados en la sesión actual. El stock vendido y las compras de cada cliente sí quedan en los CSV. Con MySQL se guarda todo, pedidos incluidos.

## Estructura

```text
src/botilleria/modelo/          entidades y reglas de negocio (sin Tkinter)
src/botilleria/persistencia/    repositorios: CSV y MySQL (conexion_mysql.py importa la librería)
src/botilleria/controladores/   traducción de la interfaz al modelo
src/botilleria/vista/           ventanas Tkinter y ttk
config/database.json            datos de conexión a MySQL
database/                       script SQL de la base y sus pruebas
data/                           clientes.csv y productos.csv
tests/                          pruebas (configuración de MySQL; el resto, pendiente)
```

## Clases del modelo

| Módulo | Clases |
| --- | --- |
| `producto.py` | `Producto` (abstracta), `Bebida`, `Snack` |
| `bodega.py` | `Bodega`: catálogo de productos (cargado desde el CSV; permite agregar) |
| `cliente.py` | `Cliente`, con indicador VIP y compras acumuladas |
| `pedido.py` | `EstadoPedido`, `DetallePedido`, `Pedido` |
| `pago.py` | `MetodoPago` (abstracta), `PagoTarjeta`, `PagoEfectivo`, `PagoBilletera`, `ResultadoPago` |
| `voucher.py` | `Voucher` (boleta de solo lectura), `crear_voucher` |
| `sistema.py` | `Botilleria`: coordina bodega, clientes, pedidos y stock |
| `errores.py`, `validacion.py`, `formato.py` | Errores, validaciones y formato de pesos |
| `controladores/controlador.py` | `Controlador`: traduce lo que escribe el usuario al modelo y cambia entre CSV y MySQL |

## Persistencia

| Módulo | Contenido |
| --- | --- |
| `persistencia/repositorio.py` | `Repositorio` (abstracta): el contrato que cumplen CSV y MySQL |
| `persistencia/repositorio_csv.py` | `RepositorioCSV` |
| `persistencia/conexion_mysql.py` | `import mysql.connector`, `ConfiguracionMySQL` (lee y guarda `database.json`) y `ConexionMySQL` |
| `persistencia/repositorio_mysql.py` | `RepositorioMySQL`: clientes, productos, pedidos y pagos |
| `vista/configuracion.py` | Ventana Configuración → Conexión a MySQL |

## Estados

```text
CREADO → PAGADO
   └──────→ CANCELADO   (también desde PAGADO)
```

## Reglas

1. No se agrega una cantidad mayor al stock, contando lo ya comprometido en otros pedidos creados.
2. El stock nunca queda negativo.
3. Un pedido puede tener varios productos; el precio de cada línea queda congelado.
4. Total = subtotal − descuento. El cliente VIP tiene 10% de descuento.
5. Un pedido no se paga dos veces. Un pago rechazado no confirma la compra ni descuenta stock.
6. El stock se descuenta una sola vez, al aprobarse el pago. Si no se puede, el cobro se anula.
7. Cancelar un pedido pagado devuelve el stock una sola vez y anula el cobro.
