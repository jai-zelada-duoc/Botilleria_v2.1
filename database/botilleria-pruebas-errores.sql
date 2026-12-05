-- PRUEBAS QUE DEBEN FALLAR (BOTILLERÍA)
-- Ejecutar DESPUÉS de botilleria-database.sql, en la pestaña SQL de phpMyAdmin.
-- Ejecuta cada prueba POR SEPARADO (copia solo un bloque, presiona Continuar y mira el error).
-- Si una prueba NO da error, esa regla de la base de datos no está funcionando.
-- Ninguna de estas sentencias modifica datos cuando falla.
-- Los números de error cambian según el servidor: XAMPP usa MariaDB (CHECK = 4025) y MySQL 8 usa 3819.

USE botilleria;

-- E1. Stock negativo.
-- Esperado: error de restricción CHECK chk_stock.
INSERT INTO productos (id_producto, nombre, precio, stock, tipo) VALUES (30, 'Prueba stock negativo', 1000, -5, 'Bebida');

-- E2. Precio cero.
-- Esperado: error de restricción CHECK chk_precio.
INSERT INTO productos (id_producto, nombre, precio, stock, tipo) VALUES (30, 'Prueba precio cero', 0, 5, 'Snack');

-- E3. Dos productos con el mismo nombre.
-- Esperado: error #1062 Duplicate entry 'Cerveza Cristal' for key 'nombre'.
INSERT INTO productos (id_producto, nombre, precio, stock, tipo) VALUES (30, 'Cerveza Cristal', 1500, 5, 'Bebida');

-- E4. Pedido de un cliente que no existe.
-- Esperado: error #1452 Cannot add or update a child row (llave foránea).
INSERT INTO pedidos (id_pedido, id_cliente, estado, subtotal, descuento, total) VALUES (30, 999, 'Creado', 0, 0, 0);

-- E5. Pedido con total negativo.
-- Esperado: error de restricción CHECK chk_total.
INSERT INTO pedidos (id_pedido, id_cliente, estado, subtotal, descuento, total) VALUES (30, 1, 'Creado', 0, 0, -1);

-- E6. Línea de pedido con cantidad 0.
-- Esperado: error de restricción CHECK (cantidad > 0).
INSERT INTO detalles_pedidos (id_pedido, id_producto, cantidad, precio_unitario) VALUES (10, 1, 0, 1500);

-- E7. El mismo producto dos veces en un pedido (el pedido 1 ya tiene el producto 1).
-- Esperado: error #1062 Duplicate entry '1-1' for key 'uq_pedido_producto'.
INSERT INTO detalles_pedidos (id_pedido, id_producto, cantidad, precio_unitario) VALUES (1, 1, 1, 1500);

-- E8. Bebida con 0 mililitros (el producto 3 existe, así que solo falla la regla de mililitros).
-- Esperado: error de restricción CHECK chk_mililitros.
INSERT INTO bebidas (id_producto, mililitros) VALUES (3, 0);

-- E9. Borrar un cliente que tiene pedidos.
-- Esperado: error #1451 Cannot delete or update a parent row (ON DELETE RESTRICT).
DELETE FROM clientes WHERE id_cliente = 2;

-- E10. Borrar un producto que ya se vendió.
-- Esperado: error #1451 Cannot delete or update a parent row (ON DELETE RESTRICT).
DELETE FROM productos WHERE id_producto = 1;
