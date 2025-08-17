"""
Configuración global de la aplicación y constantes.
"""
import os
from pathlib import Path

# Directorios
BASE_DIR = Path(__file__).parent
DB_DIR = BASE_DIR / "database"
DB_NAME = "gestor_bolsa.db"
DB_PATH = str(DB_DIR / DB_NAME)

# Configuración de la base de datos
DB_CONFIG = {
    'db_name': DB_PATH,
    'timeout': 30,
    'detect_types': 1,
    'isolation_level': 'DEFERRED'
}

# Intervalos de tiempo para gráficos
INTERVALOS_TIEMPO = {
    'Último día': '1d',
    'Última semana': '5d',
    'Último mes': '1mo',
    'Últimos 6 meses': '6mo',
    'Último año': '1y',
    'Últimos 2 años': '2y',
    'Últimos 5 años': '5y'
}

# Configuración inicial de empresas
EMPRESAS_INICIALES = {
    'AAPL': 'Apple Inc.',
    'MSFT': 'Microsoft Corporation',
    'AMZN': 'Amazon.com Inc.',
    'GOOGL': 'Alphabet Inc.',
    'TSLA': 'Tesla Inc.'
}