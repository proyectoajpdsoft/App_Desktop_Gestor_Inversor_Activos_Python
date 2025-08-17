# database/models.py

from config import EMPRESAS_INICIALES

TABLA_ACTIVOS = """
CREATE TABLE IF NOT EXISTS activos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    simbolo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    tipo TEXT DEFAULT 'Acción', -- 'Acción', 'Criptomoneda', 'Materia Prima'
    sector TEXT,
    descripcion TEXT,
    origen TEXT DEFAULT 'Manual',
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

TABLA_COMPRAS = """
CREATE TABLE IF NOT EXISTS compras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    activo_id INTEGER NOT NULL, -- Renombrado de empresa_id
    fecha_compra TIMESTAMP NOT NULL,
    precio_compra REAL NOT NULL,
    cantidad REAL NOT NULL,
    comisiones_compra REAL DEFAULT 0,
    notas TEXT,
    FOREIGN KEY (activo_id) REFERENCES activos(id) ON DELETE CASCADE
);
"""

TABLA_VENTAS = """
CREATE TABLE IF NOT EXISTS ventas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compra_id INTEGER NOT NULL,
    fecha_venta TIMESTAMP NOT NULL,
    precio_venta REAL NOT NULL,
    cantidad REAL NOT NULL,
    comisiones_venta REAL DEFAULT 0,
    FOREIGN KEY (compra_id) REFERENCES compras(id) ON DELETE CASCADE
);
"""

TABLA_ALERTAS = """
CREATE TABLE IF NOT EXISTS alertas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    activo_id INTEGER NOT NULL, -- Renombrado de empresa_id
    condicion TEXT NOT NULL,
    valor REAL NOT NULL,
    activa BOOLEAN DEFAULT 1,
    fecha_notificacion TIMESTAMP,
    FOREIGN KEY (activo_id) REFERENCES activos(id) ON DELETE CASCADE
);
"""

def crear_tablas(conn):
    cursor = conn.cursor()
    cursor.execute(TABLA_ACTIVOS)
    cursor.execute(TABLA_COMPRAS)
    cursor.execute(TABLA_VENTAS)
    cursor.execute(TABLA_ALERTAS)
    
    # Insertar acciones iniciales
    for simbolo, nombre in EMPRESAS_INICIALES.items():
        cursor.execute(
            "INSERT OR IGNORE INTO activos (simbolo, nombre, tipo, origen) VALUES (?, ?, 'Acción', 'S&P 500')",
            (simbolo, nombre)
        )