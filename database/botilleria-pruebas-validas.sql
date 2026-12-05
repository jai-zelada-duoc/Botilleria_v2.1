-- PRUEBAS VÁLIDAS DE BOTILLERÍA
-- Ejecutar DESPUÉS de botilleria-database.sql, en la pestaña SQL de phpMyAdmin.
-- Cada consulta SELECT aparece en su propio recuadro. El resultado esperado va en el comentario.

USE botilleria;

-- 1. NUEVO CLIENTE VIP
INSERT INTO clientes (id_cliente, nombre, telefono, direccion, es_vip) VALUES
    (13, 'Pablo Henríquez', '+56940000013', 'Av. Los Leones 900', TRUE);

-- 2. NUEVOS PRODUCTOS (una bebida y un snack, con su tabla hija)
INSERT INTO productos (id_producto, nombre, precio, stock, tipo) VALUES
    (23, 'Cerveza artesanal', 2500, 12, 'Bebida'),
    (24, 'Nachos', 1800, 10, 'Snack');
INSERT INTO bebidas (id_producto, mililitros) VALUES (23, 500);
INSERT INTO snacks (id_producto, categoria) VALUES (24, 'Acompañamiento');

-- 3. NUEVO PEDIDO (cliente VIP: 2 x 2.500 + 1 x 1.800 = 6.800; descuento 10% = 680; total 6.120)
INSERT INTO pedidos (id_pedido, id_cliente, estado, subtotal, descuento, total) VALUES
    (12, 13, 'Creado', 6800, 680, 6120);
INSERT INTO detalles_pedidos (id_pedido, id_producto, cantidad, precio_unitario) VALUES
    (12, 23, 2, 2500),
    (12, 24, 1, 1800);

-- 4. PAGO EN EFECTIVO (recibe 10.000, vuelto 3.880)
INSERT INTO pagos (id_pago, id_pedido, metodo_pago, estado, referencia, monto) VALUES
    (10, 12, 'Efectivo', 'Completado', 'EFE-TEST0001', 6120);
INSERT INTO pagos_efectivo (id_pago, monto_recibido, cambio) VALUES (10, 10000, 3880);

-- 5. CERRAR LA VENTA, igual que hace la aplicación al pagar:
--    el pedido pasa a Pagado, baja el stock y el cliente suma una compra.
START TRANSACTION;
UPDATE pedidos SET estado = 'Pagado' WHERE id_pedido = 12;
UPDATE productos SET stock = stock - 2 WHERE id_producto = 23;
UPDATE productos SET stock = stock - 1 WHERE id_producto = 24;
UPDATE clientes SET compras = compras + 1, total_comprado = total_comprado + 6120 WHERE id_cliente = 13;
COMMIT;

-- 6. VERIFICACIONES

-- 6.1 El subtotal de cada línea se calcula solo. Esperado: 5000.00 y 1800.00.
SELECT d.id_pedido, p.nombre, d.cantidad, d.precio_unitario, d.subtotal
FROM detalles_pedidos d
JOIN productos p ON p.id_producto = d.id_producto
WHERE d.id_pedido = 12;

-- 6.2 En todos los pedidos, total = subtotal - descuento. Esperado: la columna cuadra = 1 en las 12 filas.
SELECT id_pedido, subtotal, descuento, total, (subtotal - descuento = total) AS cuadra
FROM pedidos
ORDER BY id_pedido;

-- 6.3 El subtotal de cada pedido es la suma de sus líneas. Esperado: cuadra = 1 en las 12 filas.
SELECT p.id_pedido, p.subtotal, SUM(d.subtotal) AS suma_lineas, (p.subtotal = SUM(d.subtotal)) AS cuadra
FROM pedidos p
JOIN detalles_pedidos d ON d.id_pedido = p.id_pedido
GROUP BY p.id_pedido, p.subtotal
ORDER BY p.id_pedido;

-- 6.4 Las compras de cada cliente coinciden con sus pedidos pagados.
--     Esperado: compras = pagados y total_comprado = suma_pagados en las 13 filas.
SELECT c.id_cliente, c.nombre, c.compras, COUNT(p.id_pedido) AS pagados,
       c.total_comprado, COALESCE(SUM(p.total), 0) AS suma_pagados
FROM clientes c
LEFT JOIN pedidos p ON p.id_cliente = c.id_cliente AND p.estado = 'Pagado'
GROUP BY c.id_cliente, c.nombre, c.compras, c.total_comprado
ORDER BY c.id_cliente;

-- 6.5 El stock de los productos nuevos bajó con la venta. Esperado: 23 -> 10 y 24 -> 9.
SELECT id_producto, nombre, stock FROM productos WHERE id_producto IN (23, 24);

-- 6.6 Todo producto tiene su fila en la tabla de su tipo. Esperado: 0 filas en cada consulta.
SELECT p.id_producto, p.nombre FROM productos p
LEFT JOIN bebidas b ON b.id_producto = p.id_producto
WHERE p.tipo = 'Bebida' AND b.id_producto IS NULL;

SELECT p.id_producto, p.nombre FROM productos p
LEFT JOIN snacks s ON s.id_producto = p.id_producto
WHERE p.tipo = 'Snack' AND s.id_producto IS NULL;

-- 6.7 Boleta completa del pedido 12 (cliente, línea, medio de pago, vuelto).
SELECT c.nombre AS cliente, p.estado, pr.nombre AS producto, d.cantidad, d.subtotal,
       p.subtotal AS subtotal_pedido, p.descuento, p.total, pg.metodo_pago, pg.estado AS estado_pago, e.cambio AS vuelto
FROM pedidos p
JOIN clientes c ON c.id_cliente = p.id_cliente
JOIN detalles_pedidos d ON d.id_pedido = p.id_pedido
JOIN productos pr ON pr.id_producto = d.id_producto
JOIN pagos pg ON pg.id_pedido = p.id_pedido
LEFT JOIN pagos_efectivo e ON e.id_pago = pg.id_pago
WHERE p.id_pedido = 12;

-- 6.8 BORRADO EN CASCADA: al borrar un producto, su fila de bebidas se borra sola. Esperado: 0.
INSERT INTO productos (id_producto, nombre, precio, stock, tipo) VALUES (25, 'Producto de prueba', 1000, 1, 'Bebida');
INSERT INTO bebidas (id_producto, mililitros) VALUES (25, 100);
DELETE FROM productos WHERE id_producto = 25;
SELECT COUNT(*) AS filas_bebidas_del_producto_25 FROM bebidas WHERE id_producto = 25;

-- LIMPIEZA (opcional): deja la base como estaba antes de las pruebas.
-- Quita el signo -- del comienzo de estas líneas y ejecútalas.
-- DELETE FROM pedidos WHERE id_pedido = 12;      -- también borra sus detalles y su pago
-- DELETE FROM productos WHERE id_producto IN (23, 24);
-- DELETE FROM clientes WHERE id_cliente = 13;
