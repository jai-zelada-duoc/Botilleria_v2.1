CREATE DATABASE IF NOT EXISTS botilleria
CHARACTER SET utf8mb4
COLLATE utf8mb4_general_ci;

USE botilleria;

-- CLIENTES
CREATE TABLE clientes (
    id_cliente INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    telefono VARCHAR(15) NOT NULL,
    direccion VARCHAR(255) NOT NULL,
    es_vip BOOLEAN DEFAULT FALSE,
    compras INT NOT NULL DEFAULT 0, -- pedidos pagados acumulados
    total_comprado DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_compras CHECK (compras >= 0),
    CONSTRAINT chk_total_comprado CHECK (total_comprado >= 0)
);

-- PRODUCTOS
CREATE TABLE productos (
    id_producto INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    precio DECIMAL(10, 2) NOT NULL, -- 12345678.90
    stock INT NOT NULL,
    tipo ENUM('Bebida', 'Snack') NOT NULL,
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_precio CHECK (precio > 0),
    CONSTRAINT chk_stock CHECK (stock >= 0)
);

-- BEBIDAS
CREATE TABLE bebidas (
    id_producto INT PRIMARY KEY,
    mililitros INT NOT NULL,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto) ON DELETE CASCADE,
    CONSTRAINT chk_mililitros CHECK (mililitros > 0)
);

-- SNACKS
CREATE TABLE snacks (
    id_producto INT PRIMARY KEY,
    categoria VARCHAR(50) NOT NULL,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto) ON DELETE CASCADE
);

-- PEDIDOS
CREATE TABLE pedidos (
    id_pedido INT AUTO_INCREMENT PRIMARY KEY,
    id_cliente INT NOT NULL,
    fecha_pedido DATETIME DEFAULT CURRENT_TIMESTAMP,
    estado ENUM('Creado', 'Pagado', 'Cancelado') DEFAULT 'Creado',
    subtotal DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    descuento DECIMAL(10, 2) NOT NULL DEFAULT 0.00, -- 10% si el cliente es VIP
    total DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente) ON DELETE RESTRICT,
    CONSTRAINT chk_subtotal CHECK (subtotal >= 0),
    CONSTRAINT chk_descuento CHECK (descuento >= 0),
    CONSTRAINT chk_total CHECK (total >= 0)
);

-- DETALLES DE PEDIDOS
CREATE TABLE detalles_pedidos (
    id_detalle INT AUTO_INCREMENT PRIMARY KEY,
    id_pedido INT NOT NULL,
    id_producto INT NOT NULL,
    cantidad INT NOT NULL CHECK (cantidad > 0),
    precio_unitario DECIMAL(10, 2) NOT NULL, -- precio con el que se agregó al pedido
    subtotal DECIMAL(10, 2) GENERATED ALWAYS AS (cantidad * precio_unitario) STORED,
    FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido) ON DELETE CASCADE,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto) ON DELETE RESTRICT,
    CONSTRAINT chk_precio_unitario CHECK (precio_unitario >= 0),
    CONSTRAINT uq_pedido_producto UNIQUE (id_pedido, id_producto)
);

-- PAGOS
CREATE TABLE pagos (
    id_pago INT AUTO_INCREMENT PRIMARY KEY,
    id_pedido INT NOT NULL,
    metodo_pago ENUM('Tarjeta', 'Efectivo', 'Billetera') NOT NULL,
    estado ENUM('Completado', 'Fallido') NOT NULL,
    referencia VARCHAR(50), -- TAR-..., EFE-... o BIL-...; vacía si el pago fue rechazado
    monto DECIMAL(10, 2) NOT NULL,
    fecha_pago DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido) ON DELETE CASCADE,
    CONSTRAINT chk_monto CHECK (monto >= 0)
);

-- PAGOS CON TARJETA
CREATE TABLE pagos_tarjeta (
    id_pago INT PRIMARY KEY,
    codigo_autorizacion VARCHAR(100) NOT NULL,
    FOREIGN KEY (id_pago) REFERENCES pagos(id_pago) ON DELETE CASCADE
);

-- PAGOS CON EFECTIVO
CREATE TABLE pagos_efectivo (
    id_pago INT PRIMARY KEY,
    monto_recibido DECIMAL(10, 2) NOT NULL,
    cambio DECIMAL(10, 2) DEFAULT 0.00,
    FOREIGN KEY (id_pago) REFERENCES pagos(id_pago) ON DELETE CASCADE,
    CONSTRAINT chk_cambio CHECK (cambio >= 0)
);

-- PAGOS CON BILLETERA DIGITAL
CREATE TABLE pagos_billetera (
    id_pago INT PRIMARY KEY,
    saldo_antes DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (id_pago) REFERENCES pagos(id_pago) ON DELETE CASCADE,
    CONSTRAINT chk_saldo_antes CHECK (saldo_antes >= 0)
);

-- INDICES
CREATE INDEX idx_pedidos_fecha ON pedidos(fecha_pedido);
CREATE INDEX idx_pedidos_estado ON pedidos(estado);
CREATE INDEX idx_pedidos_cliente ON pedidos(id_cliente);
CREATE INDEX idx_producto_tipo ON productos(tipo);

-- DATOS DE EJEMPLO
-- Los datos son ficticios y coherentes entre sí: el stock ya descuenta los pedidos
-- pagados, y compras y total_comprado de cada cliente suman sus pedidos pagados.

-- CLIENTES
INSERT INTO clientes (id_cliente, nombre, telefono, direccion, es_vip, compras, total_comprado) VALUES
    (1, 'Camila Soto', '+56911112222', 'Av. Central 123', FALSE, 1, 12900),
    (2, 'Andrés Rojas', '+56933334444', 'Los Aromos 45', TRUE, 1, 8550),
    (3, 'Aimara Bormuth', '+5691234567', 'Av. Siempre Viva 111', TRUE, 1, 7560),
    (4, 'Valentina Muñoz', '+56940000004', 'Calle Los Olmos 210', FALSE, 1, 12390),
    (5, 'Matías Fuentes', '+56940000005', 'Pasaje Las Rosas 33', FALSE, 0, 0),
    (6, 'Javiera Contreras', '+56940000006', 'Av. Libertad 872', TRUE, 1, 24471),
    (7, 'Felipe Araya', '+56940000007', 'Calle Prat 456', FALSE, 0, 0),
    (8, 'Daniela Pizarro', '+56940000008', 'Los Cedros 1290', FALSE, 0, 0),
    (9, 'Sebastián Tapia', '+56940000009', 'Av. Costanera 77', TRUE, 1, 15993),
    (10, 'Constanza Vega', '+56940000010', 'Pasaje El Roble 18', FALSE, 1, 14090),
    (11, 'Ignacio Sepúlveda', '+56940000011', 'Calle Maipú 305', FALSE, 0, 0),
    (12, 'Francisca Navarro', '+56940000012', 'Av. Grecia 640', FALSE, 1, 16090);

-- PRODUCTOS (stock después de las ventas)
INSERT INTO productos (id_producto, nombre, precio, stock, tipo) VALUES
    (1, 'Cerveza Cristal', 1500, 17, 'Bebida'),
    (2, 'Cerveza Royal', 1500, 6, 'Bebida'),
    (3, 'Papas fritas', 2500, 13, 'Snack'),
    (4, 'Cerveza Escudo', 1600, 18, 'Bebida'),
    (5, 'Pisco 35° 750 ml', 7990, 11, 'Bebida'),
    (6, 'Pisco 40° 750 ml', 9990, 7, 'Bebida'),
    (7, 'Vino tinto Cabernet Sauvignon', 4990, 16, 'Bebida'),
    (8, 'Vino blanco Sauvignon Blanc', 4990, 13, 'Bebida'),
    (9, 'Vino rosé', 4590, 6, 'Bebida'),
    (10, 'Ron añejo', 12990, 7, 'Bebida'),
    (11, 'Whisky 12 años', 24990, 4, 'Bebida'),
    (12, 'Vodka', 8990, 9, 'Bebida'),
    (13, 'Gin', 14990, 5, 'Bebida'),
    (14, 'Bebida cola 1,5 L', 2200, 28, 'Bebida'),
    (15, 'Agua mineral con gas', 1100, 37, 'Bebida'),
    (16, 'Bebida energética', 1800, 25, 'Bebida'),
    (17, 'Maní salado', 1200, 20, 'Snack'),
    (18, 'Palitos salados', 1000, 24, 'Snack'),
    (19, 'Ramitas de queso', 1300, 19, 'Snack'),
    (20, 'Chocolate en barra', 1500, 26, 'Snack'),
    (21, 'Galletas de agua', 1100, 15, 'Snack'),
    (22, 'Aceitunas', 2800, 9, 'Snack');

-- BEBIDAS
INSERT INTO bebidas (id_producto, mililitros) VALUES
    (1, 355),
    (2, 355),
    (4, 355),
    (5, 750),
    (6, 750),
    (7, 750),
    (8, 750),
    (9, 750),
    (10, 750),
    (11, 750),
    (12, 750),
    (13, 750),
    (14, 1500),
    (15, 500),
    (16, 473);

-- SNACKS
INSERT INTO snacks (id_producto, categoria) VALUES
    (3, 'Acompañamiento'),
    (17, 'Frutos secos'),
    (18, 'Snack salado'),
    (19, 'Snack salado'),
    (20, 'Dulce'),
    (21, 'Acompañamiento'),
    (22, 'Acompañamiento');

-- PEDIDOS
INSERT INTO pedidos (id_pedido, id_cliente, fecha_pedido, estado, subtotal, descuento, total) VALUES
    (1, 2, '2026-11-02 18:15:00', 'Pagado', 9500, 950, 8550),
    (2, 4, '2026-11-02 19:40:00', 'Pagado', 12390, 0, 12390),
    (3, 6, '2026-11-03 12:05:00', 'Pagado', 27190, 2719, 24471),
    (4, 1, '2026-11-03 20:30:00', 'Pagado', 12900, 0, 12900),
    (5, 9, '2026-11-04 17:50:00', 'Pagado', 17770, 1777, 15993),
    (6, 5, '2026-11-05 21:10:00', 'Cancelado', 12990, 0, 12990),
    (7, 3, '2026-11-06 16:25:00', 'Pagado', 8400, 840, 7560),
    (8, 7, '2026-11-07 13:45:00', 'Creado', 11190, 0, 11190),
    (9, 10, '2026-11-08 19:00:00', 'Pagado', 14090, 0, 14090),
    (10, 8, '2026-11-09 18:20:00', 'Creado', 5400, 0, 5400),
    (11, 12, '2026-11-09 20:05:00', 'Pagado', 16090, 0, 16090);

-- DETALLES DE PEDIDOS
INSERT INTO detalles_pedidos (id_pedido, id_producto, cantidad, precio_unitario) VALUES
    (1, 1, 3, 1500),
    (1, 3, 2, 2500),
    (2, 5, 1, 7990),
    (2, 14, 2, 2200),
    (3, 11, 1, 24990),
    (3, 15, 2, 1100),
    (4, 4, 6, 1600),
    (4, 18, 2, 1000),
    (4, 19, 1, 1300),
    (5, 7, 2, 4990),
    (5, 8, 1, 4990),
    (5, 22, 1, 2800),
    (6, 10, 1, 12990),
    (7, 2, 4, 1500),
    (7, 17, 2, 1200),
    (8, 12, 1, 8990),
    (8, 14, 1, 2200),
    (9, 6, 1, 9990),
    (9, 20, 2, 1500),
    (9, 21, 1, 1100),
    (10, 16, 3, 1800),
    (11, 13, 1, 14990),
    (11, 15, 1, 1100);

-- PAGOS (el pedido 8 tiene un pago rechazado y sigue en Creado)
INSERT INTO pagos (id_pago, id_pedido, metodo_pago, estado, referencia, monto, fecha_pago) VALUES
    (1, 1, 'Efectivo', 'Completado', 'EFE-3A610479', 8550, '2026-11-02 18:19:00'),
    (2, 2, 'Tarjeta', 'Completado', 'TAR-3A62F830', 12390, '2026-11-02 19:44:00'),
    (3, 3, 'Billetera', 'Completado', 'BIL-3A64EBE7', 24471, '2026-11-03 12:09:00'),
    (4, 4, 'Efectivo', 'Completado', 'EFE-3A66DF9E', 12900, '2026-11-03 20:34:00'),
    (5, 5, 'Tarjeta', 'Completado', 'TAR-3A68D355', 15993, '2026-11-04 17:54:00'),
    (6, 7, 'Billetera', 'Completado', 'BIL-3A6AC70C', 7560, '2026-11-06 16:29:00'),
    (7, 8, 'Tarjeta', 'Fallido', NULL, 11190, '2026-11-07 13:49:00'),
    (8, 9, 'Efectivo', 'Completado', 'EFE-3A6EAE7A', 14090, '2026-11-08 19:04:00'),
    (9, 11, 'Tarjeta', 'Completado', 'TAR-3A70A231', 16090, '2026-11-09 20:09:00');

-- PAGOS CON TARJETA
INSERT INTO pagos_tarjeta (id_pago, codigo_autorizacion) VALUES
    (2, 'TAR-3A62F830'),
    (5, 'TAR-3A68D355'),
    (9, 'TAR-3A70A231');

-- PAGOS CON EFECTIVO
INSERT INTO pagos_efectivo (id_pago, monto_recibido, cambio) VALUES
    (1, 20000, 11450),
    (4, 15000, 2100),
    (8, 20000, 5910);

-- PAGOS CON BILLETERA DIGITAL
INSERT INTO pagos_billetera (id_pago, saldo_antes) VALUES
    (3, 40000),
    (6, 12000);
