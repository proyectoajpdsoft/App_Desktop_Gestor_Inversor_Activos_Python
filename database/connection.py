"""
Manejo de conexiones a la base de datos.
"""
import sqlite3
from pathlib import Path
from config import DB_CONFIG

def crear_conexion():
    """Crea y devuelve una conexión a la base de datos"""
    Path(DB_CONFIG['db_name']).parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_CONFIG['db_name'])
    conn.row_factory = sqlite3.Row  # Para acceder a las columnas por nombre
    return conn

def inicializar_bd():
    """Crea las tablas si no existen"""
    from .models import crear_tablas
    conn = crear_conexion()
    try:
        crear_tablas(conn)
        conn.commit()
    finally:
        conn.close()